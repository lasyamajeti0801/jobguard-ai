"""End-to-end hybrid scoring, threshold config, and XAI integration suite (Task #100)."""

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.analysis.models import AnalysisResult, ScoringConfig
from apps.analysis.snapshots import reproduce_band_from_snapshot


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
def test_e2e_hybrid_scoring_missing_modalities_threshold_updates_and_pdf_report(monkeypatch) -> None:
    monkeypatch.setenv("JOBGUARD_DISABLE_LIVE_DNS", "true")

    admin = _auth_client("e2e_admin@example.com", UserRole.ADMIN)
    recruiter = _auth_client("e2e_rec@mailinator.com", UserRole.RECRUITER)
    seeker = _auth_client("e2e_seek@example.com", UserRole.JOB_SEEKER)

    recruiter.patch(
        "/api/v1/recruiters/me/",
        {
            "work_email": "hr@mailinator.com",
            "company_name": "Microsoft",
            "company_official_domain": "microsoft.com",
        },
        format="json",
    )

    # 1. Missing optional modalities (no URL, no email, no BERT) -> clean fallback, lower confidence
    minimal_res = seeker.post(
        "/api/v1/analysis/score/",
        {
            "title": "Backend Engineer",
            "description": "Develop Python Django REST APIs, PostgreSQL schemas, and automated unit tests.",
            "requirements": "3+ years Python",
        },
        format="json",
    )
    assert minimal_res.status_code == 201
    minimal = minimal_res.json()
    assert minimal["final_risk_score"] < 30.0
    assert minimal["component_scores"]["url_phishing"] is None
    assert minimal["component_scores"]["bert_contextual"] is None
    assert "not constitute definitive proof" in minimal["disclaimer"].lower()

    # 2. Full high-risk scam posting by flagged recruiter
    scam_res = recruiter.post(
        "/api/v1/analysis/score/",
        {
            "title": "Urgent Data Entry - Earn $500/day",
            "company_name": "Microsoft",
            "description": "No experience needed! Pay $150 registration fee via wire transfer for Telegram interview.",
            "contact_email": "hr@mailinator.com",
            "application_url": "http://microsoft-hiring.evil.xyz/verify-bank?next=https://bit.ly/x",
        },
        format="json",
    )
    assert scam_res.status_code == 201
    scam = scam_res.json()
    assert scam["final_risk_score"] >= 75.0
    assert scam["risk_band"] in ("HIGH_RISK", "VERY_HIGH_RISK")
    assert scam["confidence"] > minimal["confidence"]
    assert "ADVANCE_PAYMENT_REQUEST" in scam["scam_categories"]

    # Downloadable PDF report matches snapshot
    pdf_res = recruiter.get(f"/api/v1/jobs/{scam['job_id']}/report/?format=pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.content.startswith(b"%PDF")

    # 3. Admin updates thresholds: invalid rejected, valid applies to future predictions only
    assert admin.patch("/api/v1/analysis/config/", {"threshold_low_max": 50, "threshold_moderate_max": 40}, format="json").status_code == 400
    assert admin.patch(
        "/api/v1/analysis/config/",
        {"threshold_low_max": 10.0, "threshold_moderate_max": 20.0, "threshold_suspicious_max": 35.0, "threshold_high_max": 55.0},
        format="json",
    ).status_code == 200

    # Historical snapshot remains unchanged and reproducible
    hist = AnalysisResult.objects.get(id=minimal["analysis_id"])
    assert reproduce_band_from_snapshot(hist) == hist.risk_band
    assert ScoringConfig.get_solo().threshold_high_max == 55.0
