"""Integration and latency tests for POST /api/v1/analysis/score/ facade (Task #098)."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.analysis.models import AnalysisResult, XAIExplanation


@pytest.mark.django_db
def test_realtime_unified_score_api_orchestration_and_latency() -> None:
    user = User.objects.create_user(
        email="rt_score@example.com", password="ComplexPass!2026", full_name="RT", role=UserRole.JOB_SEEKER
    )
    client = APIClient()
    token = client.post(
        "/api/v1/auth/login/",
        {"email": user.email, "password": "ComplexPass!2026"},
        format="json",
    ).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    res = client.post(
        "/api/v1/analysis/score/",
        {
            "title": "Remote Data Entry Clerk - $65/hr Immediate Start",
            "company_name": "Global Apex Staffing",
            "description": "No experience needed. Pay $150 refundable registration fee via wire transfer for Telegram interview.",
            "salary_min": 120000,
            "salary_max": 135000,
            "employment_type": "FULL_TIME",
            "location": "Remote",
            "is_remote": True,
            "contact_email": "hr.apex@gmail.com",
            "application_url": "https://bit.ly/apply-apex-fast",
        },
        format="json",
    )
    assert res.status_code == 201
    data = res.json()
    assert data["final_risk_score"] >= 65.0
    assert data["risk_band"] in ("HIGH_RISK", "VERY_HIGH_RISK")
    assert "ADVANCE_PAYMENT_REQUEST" in data["scam_categories"]
    assert data["latency_ms"] < 1500.0
    assert len(data["xai"]["highlighted_sentences"]) >= 1
    assert len(data["xai"]["counterfactuals"]) >= 1
    assert "not constitute definitive proof" in data["disclaimer"].lower()

    assert AnalysisResult.objects.filter(id=data["analysis_id"]).exists()
    assert XAIExplanation.objects.filter(analysis_id=data["analysis_id"]).exists()
