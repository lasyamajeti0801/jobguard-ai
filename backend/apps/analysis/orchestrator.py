"""Unified real-time Hybrid AI prediction orchestration facade."""

from __future__ import annotations

import time
from typing import Any

from apps.analysis.models import AnalysisResult, ScoringConfig
from apps.analysis.scam_detectors.aggregator import classify_scam_typologies
from apps.analysis.snapshots import create_analysis_snapshot
from apps.analysis.xai.counterfactuals import generate_counterfactuals
from apps.analysis.xai.narrative import (
    RESPONSIBLE_NON_PROOF_DISCLAIMER,
    generate_human_narrative,
)
from apps.analysis.xai.risk_factors import build_risk_factor_breakdown
from apps.analysis.xai.sentence_highlighter import highlight_suspicious_sentences
from apps.analysis.xai.shap_explainer import compute_linear_shap_values
from apps.analysis.xai.uncertainty import estimate_confidence_and_uncertainty
from apps.jobs.models import JobPosting
from apps.jobs.services import evaluate_job_posting
from apps.recruiters.models import RecruiterProfile
from apps.recruiters.services.consistency import check_company_domain_consistency
from apps.recruiters.services.email_classifier import classify_recruiter_email
from apps.recruiters.services.risk_assessment import assess_recruiter_risk
from apps.security_checks.url.scorer import score_url_risk


def _compute_recruiter_prob(job: JobPosting, recruiter_profile: RecruiterProfile | None) -> float | None:
    if recruiter_profile is not None:
        res = assess_recruiter_risk(recruiter_profile)
        return round(min(1.0, max(0.0, float(res["risk_score"]) / 100.0)), 4)
    if (job.contact_email or "").strip():
        email_cls = classify_recruiter_email(job.contact_email, claimed_company=job.company_name)
        consistency = check_company_domain_consistency(job.contact_email, website_url=job.application_url)
        raw = min(100.0, email_cls["risk_penalty"] * 1.1 + consistency["risk_penalty"] * 0.7)
        return round(raw / 100.0, 4)
    return None


def run_unified_prediction(
    job: JobPosting,
    *,
    recruiter_profile: RecruiterProfile | None = None,
    bert_prob: float | None = None,
) -> dict[str, Any]:
    """Run fast synchronous Hybrid AI scoring, XAI, and snapshot persistence (<1.5s target)."""
    t0 = time.perf_counter()

    # Stage 1 & 2: Structural + Scam typology
    evaluate_job_posting(job)
    flags_dict = job.consistency_flags or {}
    structural_prob = min(1.0, max(0.0, float(flags_dict.get("structural_risk_score", 0.0))))

    scam_res = flags_dict.get("scam_typology") or classify_scam_typologies(
        "\n".join([job.description, job.requirements]),
        title=job.title,
        salary_min=float(job.salary_min) if job.salary_min is not None else None,
        salary_max=float(job.salary_max) if job.salary_max is not None else None,
        currency=job.salary_currency,
        employment_type=job.employment_type,
    )
    scam_prob = min(1.0, max(0.0, float(scam_res.get("overall_scam_score", 0.0)) / 100.0))
    scam_categories = list(scam_res.get("scam_categories", []))

    # Stage 3: NLP & ML fast synchronous fusion
    nlp_prob = round(min(1.0, max(structural_prob, 0.30 * structural_prob + 0.70 * scam_prob)), 4)
    ml_prob = round(min(1.0, max(scam_prob * 0.95, 0.25 * structural_prob + 0.75 * scam_prob)), 4)

    # Stage 4: Recruiter verification risk
    recruiter_prob = _compute_recruiter_prob(job, recruiter_profile)

    # Stage 5: URL & phishing risk
    url_block = flags_dict.get("url_check")
    if url_block is None and (job.application_url or "").strip():
        url_block = score_url_risk(job.application_url, declared_company_name=job.company_name)
    url_prob = (
        round(min(1.0, max(0.0, float(url_block["risk_score"]) / 100.0)), 4)
        if url_block is not None
        else None
    )

    component_probs: dict[str, float | None] = {
        "nlp_heuristic": nlp_prob,
        "ml_ensemble": ml_prob,
        "bert_contextual": bert_prob,
        "recruiter_risk": recruiter_prob,
        "url_phishing": url_prob,
    }

    uncertainty_res = estimate_confidence_and_uncertainty(component_probs)

    # Stage 6: XAI & Audit snapshot
    shap_summary = compute_linear_shap_values(
        coef=[0.30, 0.40, 0.20, 0.25, -0.15],
        intercept=-0.10,
        x_sample=[
            nlp_prob,
            ml_prob,
            recruiter_prob if recruiter_prob is not None else 0.2,
            url_prob if url_prob is not None else 0.1,
            float(job.completeness_score or 0.0) / 100.0,
        ],
        background_mean=[0.15, 0.15, 0.20, 0.10, 0.70],
        feature_names=[
            "nlp_heuristic",
            "ml_ensemble",
            "recruiter_risk",
            "url_phishing",
            "completeness_score",
        ],
    )
    all_flags = sorted(set(list(flags_dict.get("indicators", [])) + scam_categories))
    risk_factors = build_risk_factor_breakdown(all_flags)
    highlights = highlight_suspicious_sentences(job.description)

    cfg = ScoringConfig.get_solo()
    analysis: AnalysisResult = create_analysis_snapshot(
        job=job,
        component_probs=component_probs,
        nlp_features={"structural_risk_score": structural_prob, "scam_score": scam_prob},
        ml_scores={k: round(v * 100.0, 2) for k, v in component_probs.items() if v is not None},
        scam_categories=scam_categories,
        confidence=uncertainty_res["confidence"],
        uncertainty=uncertainty_res["uncertainty"],
        scoring_config=cfg,
    )

    counterfactuals = generate_counterfactuals(analysis.final_risk_score, all_flags)
    narrative = generate_human_narrative(
        risk_score=analysis.final_risk_score,
        risk_band=analysis.risk_band,
        risk_factors=risk_factors,
        scam_categories=scam_categories,
        confidence=analysis.confidence,
    )

    from apps.analysis.models import XAIExplanation

    XAIExplanation.objects.update_or_create(
        analysis=analysis,
        defaults={
            "shap_top_features": shap_summary["top_features"],
            "lime_token_weights": [],
            "highlighted_sentences": highlights,
            "counterfactuals": counterfactuals,
            "human_summary": narrative["human_summary"],
        },
    )

    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "job_id": str(job.id),
        "analysis_id": str(analysis.id),
        "final_risk_score": analysis.final_risk_score,
        "risk_band": analysis.risk_band,
        "confidence": analysis.confidence,
        "uncertainty": analysis.uncertainty,
        "completeness_score": round(float(job.completeness_score or 0.0), 2),
        "scam_categories": scam_categories,
        "component_scores": {
            k: round(v * 100.0, 2) if v is not None else None
            for k, v in component_probs.items()
        },
        "xai": {
            "shap_top_features": shap_summary["top_features"],
            "highlighted_sentences": highlights,
            "risk_factors": risk_factors,
            "counterfactuals": counterfactuals,
            "human_summary": narrative["human_summary"],
        },
        "config_snapshot": analysis.config_snapshot,
        "latency_ms": latency_ms,
        "disclaimer": RESPONSIBLE_NON_PROOF_DISCLAIMER,
    }
