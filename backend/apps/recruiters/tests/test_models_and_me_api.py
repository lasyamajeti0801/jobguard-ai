"""Tests for Company, RecruiterProfile models, and /api/v1/recruiters/me/ endpoint."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.recruiters.models import VerificationStatus


def _auth_client(email: str, role: str) -> APIClient:
    user = User.objects.create_user(email=email, password="ComplexPass!2026", full_name=email, role=role)
    client = APIClient()
    tokens = client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "ComplexPass!2026"},
        format="json",
    ).json()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
    return client


@pytest.mark.django_db
def test_recruiter_me_get_patch_and_rbac_isolation() -> None:
    seeker = _auth_client("seeker_rec@example.com", UserRole.JOB_SEEKER)
    recruiter = _auth_client("talent@northstarlabs.io", UserRole.RECRUITER)

    # Job Seeker is forbidden from /recruiters/me/
    assert seeker.get("/api/v1/recruiters/me/").status_code == 403

    res_get = recruiter.get("/api/v1/recruiters/me/")
    assert res_get.status_code == 200
    assert res_get.json()["verification_status"] == VerificationStatus.PENDING
    assert res_get.json()["email_domain"] == "northstarlabs.io"

    res_patch = recruiter.patch(
        "/api/v1/recruiters/me/",
        {
            "work_email": "hiring@northstarlabs.io",
            "phone_number": "+1-415-555-0192",
            "linkedin_url": "https://www.linkedin.com/company/northstar-labs",
            "company_name": "Northstar Labs Inc.",
            "company_website_url": "https://northstarlabs.io",
            "company_official_domain": "northstarlabs.io",
            "company_industry": "Software",
            "company_registration_number": "DE-992817",
        },
        format="json",
    )
    assert res_patch.status_code == 200
    data = res_patch.json()
    assert data["work_email"] == "hiring@northstarlabs.io"
    assert data["company"]["name"] == "Northstar Labs Inc."
    assert data["company"]["official_domain"] == "northstarlabs.io"
