"""Comprehensive XAI fidelity, offset, counterfactual, and report regression tests (Task #090)."""

import numpy as np
import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.analysis.xai.counterfactuals import generate_counterfactuals
from apps.analysis.xai.lime_explainer import LimeTextAttributionService
from apps.analysis.xai.narrative import generate_human_narrative
from apps.analysis.xai.report_export import build_xai_explanation_bundle, render_xai_pdf_bytes
from apps.analysis.xai.risk_factors import build_risk_factor_breakdown
from apps.analysis.xai.schemas import build_feature_importance_payload
from apps.analysis.xai.sentence_highlighter import highlight_suspicious_sentences
from apps.analysis.xai.shap_explainer import explain_tabular_prediction
from apps.analysis.xai.uncertainty import estimate_confidence_and_uncertainty
from apps.jobs.models import JobPosting
from apps.jobs.services import evaluate_job_posting


def test_offline_xai_pipeline_fidelity_and_invariants() -> None:
    # 1. Non-linear baseline additive SHAP check
    def mock_prob(arr: np.ndarray) -> np.ndarray:
        return np.clip(0.15 + 0.5 * arr[:, 0] + 0.3 * arr[:, 1] - 0.1 * arr[:, 2], 0.0, 1.0)

    bg = np.array([[0.1, 0.1, 0.8], [0.2, 0.0, 0.9]])
    sample = np.array([0.9, 0.8, 0.2])
    shap_res = explain_tabular_prediction(mock_prob, sample, bg, ["scam_score", "url_score", "completeness"])
    assert abs(shap_res["shap_sum"] - shap_res["prediction_margin"]) < 1e-4

    payload = build_feature_importance_payload(shap_res)
    assert abs(payload["waterfall_steps"][-1]["cumulative"] - payload["prediction_margin"]) < 1e-4

    # 2. LIME + Sentence highlighting + offsets
    svc = LimeTextAttributionService(num_samples=25, max_seconds=1.5)
    lime_res = svc.explain(
        "Pay registration fee via wire transfer.",
        lambda texts: np.asarray([[0.1, 0.9] if "fee" in t else [0.9, 0.1] for t in texts]),
        analysis_id="xai-reg-1",
    )
    text = "Join our engineering team! Pay $150 registration fee via wire transfer.\nApply on our portal."
    highlights = highlight_suspicious_sentences(text, lime_token_weights=lime_res["token_weights"])
    assert len(highlights) >= 1
    for hl in highlights:
        assert text[hl["start"] : hl["end"]] == hl["sentence"]

    # 3. Risk factors, counterfactuals, narrative, uncertainty
    factors = build_risk_factor_breakdown(["ADVANCE_PAYMENT_REQUEST", "OPAQUE_URL_SHORTENER"])
    assert factors[0]["severity"] == "HIGH"
    cfs = generate_counterfactuals(82.0, ["ADVANCE_PAYMENT_REQUEST", "OPAQUE_URL_SHORTENER"])
    assert all(cf["projected_score"] < 82.0 for cf in cfs)
    unc = estimate_confidence_and_uncertainty(
        {"nlp_heuristic": 0.9, "ml_ensemble": 0.88, "bert_contextual": None, "recruiter_risk": 0.85, "url_phishing": 0.87}
    )
    assert 0.0 < unc["confidence"] < 1.0
    narr = generate_human_narrative(82.0, "VERY_HIGH_RISK", risk_factors=factors, confidence=unc["confidence"])
    assert "not constitute definitive proof" in narr["disclaimer"].lower()


@pytest.mark.django_db
def test_xai_bundle_pdf_and_analyst_access() -> None:
    seeker = User.objects.create_user(email="xai_s@example.com", password="ComplexPass!2026", full_name="Seeker", role=UserRole.JOB_SEEKER)
    analyst = User.objects.create_user(email="xai_a@example.com", password="ComplexPass!2026", full_name="Analyst", role=UserRole.FRAUD_ANALYST)

    job = JobPosting.objects.create(
        submitted_by=seeker,
        title="Data Entry Clerk",
        description="Urgent! Pay $100 registration fee via wire transfer for Telegram interview.",
        application_url="https://bit.ly/fast-job",
    )
    evaluate_job_posting(job)
    bundle = build_xai_explanation_bundle(job)
    pdf = render_xai_pdf_bytes(bundle)
    assert pdf.startswith(b"%PDF")
    assert len(pdf) > 500

    client = APIClient()
    token = client.post(
        "/api/v1/auth/login/",
        {"email": analyst.email, "password": "ComplexPass!2026"},
        format="json",
    ).json()["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    res_pdf = client.get(f"/api/v1/jobs/{job.id}/report/?format=pdf")
    assert res_pdf.status_code == 200
    assert res_pdf.content.startswith(b"%PDF")
