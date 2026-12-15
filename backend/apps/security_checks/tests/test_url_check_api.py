"""API integration tests for POST /api/v1/security/url-check/ and URLCheck persistence."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.security_checks.models import URLCheck


def _auth_client(email: str, role: str = UserRole.JOB_SEEKER) -> APIClient:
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
def test_url_check_endpoint_scores_phishing_and_clean_links() -> None:
    anon = APIClient()
    assert anon.post("/api/v1/security/url-check/", {"url": "https://example.com"}, format="json").status_code == 401

    seeker = _auth_client("url_seeker@example.com", UserRole.JOB_SEEKER)
    phish_res = seeker.post(
        "/api/v1/security/url-check/",
        {
            "url": "http://microsoft-hiring.evil.xyz/verify-bank?next=https://bit.ly/claim",
            "declared_company_name": "Microsoft",
            "expected_domain": "microsoft.com",
        },
        format="json",
    )
    assert phish_res.status_code == 201
    phish = phish_res.json()
    assert phish["risk_score"] >= 80.0
    assert phish["risk_band"] == "VERY_HIGH_RISK"
    assert phish["impersonated_brand"] == "microsoft"
    assert "BRAND_IMPERSONATION_IN_URL" in phish["risk_indicators"]
    assert "CHAINED_EXTERNAL_REDIRECT" in phish["risk_indicators"]
    assert "probabilistic" in phish["disclaimer"].lower()

    clean_res = seeker.post(
        "/api/v1/security/url-check/",
        {
            "url": "https://careers.northstarlabs.io/jobs/backend-engineer",
            "declared_company_name": "Northstar Labs",
            "expected_domain": "northstarlabs.io",
        },
        format="json",
    )
    assert clean_res.status_code == 201
    assert clean_res.json()["risk_score"] < 20.0
    assert clean_res.json()["risk_band"] == "LOW_RISK"
    assert URLCheck.objects.count() == 2

    # Scoping check
    other_seeker = _auth_client("other_url@example.com", UserRole.JOB_SEEKER)
    analyst = _auth_client("analyst_url@example.com", UserRole.FRAUD_ANALYST)
    assert len(other_seeker.get("/api/v1/security/url-checks/").json()) == 0
    assert len(analyst.get("/api/v1/security/url-checks/").json()) == 2
