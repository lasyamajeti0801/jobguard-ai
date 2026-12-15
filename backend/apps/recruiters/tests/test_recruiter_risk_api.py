"""Integration tests for GET /api/v1/recruiters/{id}/risk/ unified assessment."""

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
def test_unified_recruiter_risk_assessment_endpoint(monkeypatch) -> None:
    monkeypatch.setenv("JOBGUARD_DISABLE_LIVE_DNS", "true")

    good_rec = _auth_client("talent@northstarlabs.io", UserRole.RECRUITER)
    bad_rec = _auth_client("scam@mailinator.com", UserRole.RECRUITER)
    seeker = _auth_client("seeker_risk@example.com", UserRole.JOB_SEEKER)

    good_profile = good_rec.patch(
        "/api/v1/recruiters/me/",
        {
            "work_email": "talent@northstarlabs.io",
            "phone_number": "+1-415-555-0144",
            "linkedin_url": "https://www.linkedin.com/company/northstar-labs",
            "company_name": "Northstar Labs",
            "company_website_url": "https://northstarlabs.io",
            "company_official_domain": "northstarlabs.io",
            "company_industry": "Software",
            "company_registration_number": "DE-441122",
            "company_bio": "Enterprise software engineering organization building reliable hiring tools.",
        },
        format="json",
    ).json()
    # Promote verification status for badge check
    from apps.recruiters.models import RecruiterProfile

    RecruiterProfile.objects.filter(id=good_profile["id"]).update(verification_status=VerificationStatus.VERIFIED)

    bad_profile = bad_rec.patch(
        "/api/v1/recruiters/me/",
        {
            "work_email": "hr@mailinator.com",
            "phone_number": "Telegram only",
            "company_name": "Microsoft",
            "company_official_domain": "microsoft.com",
            "company_bio": "DM me on Telegram for urgent work from home hiring.",
        },
        format="json",
    ).json()

    good_risk = seeker.get(f"/api/v1/recruiters/{good_profile['id']}/risk/")
    bad_risk = seeker.get(f"/api/v1/recruiters/{bad_profile['id']}/risk/")

    assert good_risk.status_code == 200
    assert bad_risk.status_code == 200

    g = good_risk.json()
    b = bad_risk.json()
    assert g["verification_badge"] == "VERIFIED_CORPORATE"
    assert g["domain_matches_company"] is True
    assert g["risk_score"] < 35.0
    assert "probabilistic" in g["disclaimer"].lower()

    assert b["verification_badge"] == "HIGH_RISK_FLAGGED"
    assert b["is_disposable_email"] is True
    assert b["domain_matches_company"] is False
    assert b["risk_score"] >= 65.0
    assert "DISPOSABLE_EMAIL_DOMAIN" in b["flags"]
    assert "COMPANY_EMAIL_DOMAIN_MISMATCH" in b["flags"]
