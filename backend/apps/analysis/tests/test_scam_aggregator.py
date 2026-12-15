"""Unit and API tests for multi-label scam typology aggregator (Task #080)."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.analysis.scam_detectors.aggregator import classify_scam_typologies


def test_multi_label_scam_typology_aggregator() -> None:
    compound = (
        "URGENT HIRING! Apply within 2 hours, only 3 spots left. "
        "No experience needed, earn $500/day. Complete your Telegram interview, "
        "upload your social security number, and pay $150 registration fee via wire transfer."
    )
    res = classify_scam_typologies(compound, title="Remote Data Entry")
    expected = {
        "ADVANCE_PAYMENT_REQUEST",
        "FAKE_INTERVIEW",
        "UNREALISTIC_SALARY",
        "IDENTITY_THEFT_ATTEMPT",
        "URGENT_RECRUITMENT",
    }
    assert expected.issubset(set(res["scam_categories"]))
    assert res["overall_scam_score"] >= 85.0
    assert "probabilistic" in res["disclaimer"].lower()

    clean = classify_scam_typologies(
        "Design Django REST endpoints, PostgreSQL schemas, and automated Pytest suites.",
        title="Backend Software Engineer",
        salary_min=120000,
        salary_max=145000,
        employment_type="FULL_TIME",
    )
    assert clean["scam_categories"] == []
    assert clean["overall_scam_score"] == 0.0


@pytest.mark.django_db
def test_scam_typology_api_endpoint() -> None:
    user = User.objects.create_user(
        email="scam_api@example.com", password="ComplexPass!2026", full_name="API", role=UserRole.JOB_SEEKER
    )
    client = APIClient()
    token = client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "ComplexPass!2026"},
        format="json",
    ).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    res = client.post(
        "/api/v1/analysis/scam-typology/",
        {
            "title": "Package Reshipper",
            "description": "Forward packages from home and deposit this check to buy equipment from our vendor.",
        },
        format="json",
    )
    assert res.status_code == 200
    payload = res.json()
    assert "WFH_TASK_RESHIP_SCAM" in payload["scam_categories"]
    assert "BANK_AND_CHECK_SCAM" in payload["scam_categories"]
    assert payload["overall_scam_score"] > 60.0
