"""Immutable audit snapshot helpers for persisting scoring config & model versions."""

from __future__ import annotations

from typing import Any

from apps.analysis.models import AnalysisResult, ModelVersion, ScoringConfig, XAIExplanation
from apps.analysis.risk_bands import ThresholdConfig, classify_risk_band
from apps.analysis.scoring import compute_hybrid_risk_score
from apps.analysis.xai.narrative import RESPONSIBLE_NON_PROOF_DISCLAIMER
from apps.jobs.models import JobPosting


def create_analysis_snapshot(
    *,
    job: JobPosting,
    component_probs: dict[str, float | None],
    nlp_features: dict[str, Any] | None = None,
    ml_scores: dict[str, Any] | None = None,
    scam_categories: list[str] | None = None,
    confidence: float = 0.8,
    uncertainty: float = 0.2,
    xai_payload: dict[str, Any] | None = None,
    model_version: ModelVersion | None = None,
    scoring_config: ScoringConfig | None = None,
) -> AnalysisResult:
    """Persist an AnalysisResult freezing exact thresholds, weights, and model version used."""
    cfg = scoring_config or ScoringConfig.get_solo()
    thresholds = cfg.to_threshold_config()
    weights = dict(cfg.ensemble_weights or {})

    scored = compute_hybrid_risk_score(component_probs, weights=weights)
    final_score = float(scored["final_risk_score"])
    risk_band = classify_risk_band(final_score, thresholds=thresholds)

    active_mv = model_version or ModelVersion.objects.filter(is_active=True).first()
    snapshot = {
        "thresholds": thresholds.to_dict(),
        "configured_weights": weights,
        "active_weights": scored["active_weights"],
        "missing_components": scored["missing_components"],
        "model_version_id": str(active_mv.id) if active_mv else None,
        "model_version_tag": active_mv.version_tag if active_mv else None,
    }

    analysis = AnalysisResult.objects.create(
        job=job,
        model_version=active_mv,
        nlp_features=nlp_features or {},
        ml_scores=ml_scores or scored["component_scores"],
        dl_score=(
            round(float(component_probs["bert_contextual"]) * 100.0, 2)
            if component_probs.get("bert_contextual") is not None
            else None
        ),
        recruiter_risk_score=(
            round(float(component_probs["recruiter_risk"]) * 100.0, 2)
            if component_probs.get("recruiter_risk") is not None
            else None
        ),
        url_risk_score=(
            round(float(component_probs["url_phishing"]) * 100.0, 2)
            if component_probs.get("url_phishing") is not None
            else None
        ),
        final_risk_score=final_score,
        risk_band=risk_band,
        confidence=round(float(confidence), 4),
        uncertainty=round(float(uncertainty), 4),
        scam_categories=list(scam_categories or []),
        config_snapshot=snapshot,
        disclaimer=RESPONSIBLE_NON_PROOF_DISCLAIMER,
    )

    if xai_payload is not None:
        XAIExplanation.objects.create(
            analysis=analysis,
            shap_top_features=xai_payload.get("shap_top_features", []),
            lime_token_weights=xai_payload.get("lime_token_weights", []),
            highlighted_sentences=xai_payload.get("highlighted_sentences", []),
            counterfactuals=xai_payload.get("counterfactuals", []),
            human_summary=xai_payload.get("human_summary", ""),
        )

    return analysis


def reproduce_band_from_snapshot(analysis: AnalysisResult) -> str:
    """Recompute risk band purely from the frozen config_snapshot stored on AnalysisResult."""
    t = (analysis.config_snapshot or {}).get("thresholds") or {}
    cfg = ThresholdConfig(
        low_max=float(t.get("low_max", 20.0)),
        moderate_max=float(t.get("moderate_max", 40.0)),
        suspicious_max=float(t.get("suspicious_max", 60.0)),
        high_max=float(t.get("high_max", 80.0)),
    )
    return classify_risk_band(analysis.final_risk_score, thresholds=cfg)
