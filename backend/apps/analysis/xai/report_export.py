"""Downloadable XAI explanation report builder (ReportLab PDF & JSON bundle)."""

from __future__ import annotations

from io import BytesIO
from typing import Any

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from rest_framework.renderers import BaseRenderer

from apps.analysis.xai.counterfactuals import generate_counterfactuals
from apps.analysis.xai.narrative import (
    RESPONSIBLE_NON_PROOF_DISCLAIMER,
    generate_human_narrative,
)
from apps.analysis.xai.risk_factors import build_risk_factor_breakdown
from apps.analysis.xai.schemas import build_feature_importance_payload
from apps.analysis.xai.sentence_highlighter import highlight_suspicious_sentences
from apps.analysis.xai.shap_explainer import compute_linear_shap_values
from apps.jobs.models import JobPosting


class PDFBinaryRenderer(BaseRenderer):
    """DRF renderer enabling native `?format=pdf` downloads."""

    media_type = "application/pdf"
    format = "pdf"
    charset = None
    render_style = "binary"

    def render(self, data: Any, accepted_media_type: str | None = None, renderer_context: dict | None = None) -> bytes:
        if isinstance(data, (bytes, bytearray)):
            return bytes(data)
        return render_xai_pdf_bytes(data if isinstance(data, dict) else {"summary": str(data)})


def _band_for_score(score: float) -> str:
    if score <= 20.0:
        return "LOW_RISK"
    if score <= 40.0:
        return "MODERATE_RISK"
    if score <= 60.0:
        return "SUSPICIOUS"
    if score <= 80.0:
        return "HIGH_RISK"
    return "VERY_HIGH_RISK"


def build_xai_explanation_bundle(job: JobPosting) -> dict[str, Any]:
    """Assemble full XAI explanation payload (SHAP summary, highlights, factors, counterfactuals)."""
    flags_dict = job.consistency_flags or {}
    structural_score = float(flags_dict.get("structural_risk_score", 0.0)) * 100.0
    scam_block = flags_dict.get("scam_typology") or {}
    scam_score = float(scam_block.get("overall_scam_score", 0.0))
    url_block = flags_dict.get("url_check") or {}
    url_score = float(url_block.get("risk_score", 0.0))

    active_scores = [structural_score]
    if scam_block:
        active_scores.append(scam_score)
    if url_block:
        active_scores.append(url_score)
    risk_score = round(min(100.0, max(active_scores)), 2) if active_scores else 0.0
    risk_band = _band_for_score(risk_score)

    all_flags = list(flags_dict.get("indicators", []))
    scam_categories = list(scam_block.get("scam_categories", []))
    all_flags_combined = all_flags + scam_categories

    shap_summary = compute_linear_shap_values(
        coef=[0.35, 0.45, 0.25, -0.20],
        intercept=-0.1,
        x_sample=[
            structural_score / 100.0,
            scam_score / 100.0,
            url_score / 100.0,
            float(job.completeness_score or 0.0) / 100.0,
        ],
        background_mean=[0.2, 0.1, 0.1, 0.7],
        feature_names=["structural_risk", "scam_typology_score", "url_phishing_risk", "completeness_score"],
    )
    feature_importance = build_feature_importance_payload(shap_summary)
    highlights = highlight_suspicious_sentences(job.description)
    risk_factors = build_risk_factor_breakdown(all_flags_combined)
    counterfactuals = generate_counterfactuals(risk_score, all_flags_combined)
    narrative = generate_human_narrative(
        risk_score=risk_score,
        risk_band=risk_band,
        risk_factors=risk_factors,
        scam_categories=scam_categories,
        confidence=0.85,
    )

    return {
        "job_id": str(job.id),
        "title": job.title,
        "company_name": job.company_name,
        "risk_score": risk_score,
        "risk_band": risk_band,
        "completeness_score": round(float(job.completeness_score or 0.0), 2),
        "scam_categories": scam_categories,
        "human_summary": narrative["human_summary"],
        "feature_importance": feature_importance,
        "highlighted_sentences": highlights,
        "risk_factors": risk_factors,
        "counterfactuals": counterfactuals,
        "disclaimer": RESPONSIBLE_NON_PROOF_DISCLAIMER,
    }


def render_xai_pdf_bytes(bundle: dict[str, Any]) -> bytes:
    """Render an XAI explanation bundle into a clean formatted ReportLab PDF."""
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter
    y = height - 50

    def write_line(text: str, font: str = "Helvetica", size: int = 10, step: int = 15) -> None:
        nonlocal y
        if y < 60:
            pdf.showPage()
            y = height - 50
        pdf.setFont(font, size)
        pdf.drawString(48, y, text[:95])
        y -= step

    write_line("JobGuard AI - Explainable Fraud Risk Report", font="Helvetica-Bold", size=15, step=22)
    write_line(f"Job ID: {bundle.get('job_id', '')}")
    write_line(f"Title: {bundle.get('title', '')} | Company: {bundle.get('company_name', '') or 'N/A'}")
    write_line(
        f"Risk Score: {bundle.get('risk_score', 0.0)} / 100  |  Band: {bundle.get('risk_band', '')}",
        font="Helvetica-Bold",
        size=11,
        step=20,
    )

    write_line("Narrative Summary:", font="Helvetica-Bold", size=11, step=16)
    summary = str(bundle.get("human_summary", ""))
    for idx in range(0, len(summary), 90):
        write_line(summary[idx : idx + 90])

    y -= 6
    write_line("Top Feature Drivers (SHAP Summary):", font="Helvetica-Bold", size=11, step=16)
    for item in (bundle.get("feature_importance", {}).get("local_bar_series", []))[:5]:
        write_line(f" - {item['label']}: impact={item['impact']:+.4f} ({item['direction']})")

    y -= 6
    write_line("Highlighted Suspicious Sentences:", font="Helvetica-Bold", size=11, step=16)
    highlights = bundle.get("highlighted_sentences", [])
    if not highlights:
        write_line(" - None detected above highlight threshold.")
    for hl in highlights[:5]:
        write_line(f" - [{hl['reason_tag']}] ({hl['risk_score']:.2f}): {hl['sentence']}")

    y -= 6
    write_line("Counterfactual What-If Guidance:", font="Helvetica-Bold", size=11, step=16)
    cfs = bundle.get("counterfactuals", [])
    if not cfs:
        write_line(" - No counterfactual reductions required for low-risk posting.")
    for cf in cfs[:3]:
        write_line(f" - {cf['statement']}")

    y -= 8
    write_line("Responsible AI Notice:", font="Helvetica-Bold", size=10, step=14)
    write_line(str(bundle.get("disclaimer", RESPONSIBLE_NON_PROOF_DISCLAIMER)))

    pdf.save()
    return buffer.getvalue()
