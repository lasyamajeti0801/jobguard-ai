"""Unit tests for company information validation checklist."""

import pytest

from apps.accounts.models import User, UserRole
from apps.recruiters.models import Company, RecruiterProfile
from apps.recruiters.services.company_validator import (
    is_valid_http_url,
    is_valid_linkedin_url,
    validate_company_info,
)


def test_url_and_linkedin_pattern_validators() -> None:
    assert is_valid_http_url("https://northstarlabs.io/careers") is True
    assert is_valid_http_url("ftp://northstarlabs.io") is False
    assert is_valid_linkedin_url("https://www.linkedin.com/company/northstar-labs/") is True
    assert is_valid_linkedin_url("https://evil.com/linkedin.com/company/fake") is False


@pytest.mark.django_db
def test_validate_company_info_checklist_scoring() -> None:
    user_complete = User.objects.create_user(
        email="complete@northstar.io", password="ComplexPass!2026", full_name="Complete", role=UserRole.RECRUITER
    )
    company = Company.objects.create(
        name="Northstar Labs",
        website_url="https://northstar.io",
        official_domain="northstar.io",
        industry="Software Engineering",
        registration_number="DE-882190",
        bio="Enterprise AI reliability platform building fraud detection infrastructure.",
    )
    profile_ok = RecruiterProfile.objects.create(
        user=user_complete,
        company=company,
        linkedin_url="https://linkedin.com/company/northstar-labs",
    )
    res_ok = validate_company_info(profile_ok)
    assert res_ok["completeness_score"] == 100.0
    assert res_ok["flags"] == []
    assert res_ok["risk_penalty"] == 0.0

    user_sparse = User.objects.create_user(
        email="sparse@gmail.com", password="ComplexPass!2026", full_name="Sparse", role=UserRole.RECRUITER
    )
    profile_sparse = RecruiterProfile.objects.create(user=user_sparse)
    res_sparse = validate_company_info(profile_sparse)
    assert res_sparse["completeness_score"] == 0.0
    assert len(res_sparse["checklist"]) == 5
    assert res_sparse["risk_penalty"] == 30.0
