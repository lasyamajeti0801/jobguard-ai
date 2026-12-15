"""Deterministic template NLG engine generating plain-English risk explanations."""

from __future__ import annotations

from typing import Any, Sequence

RESPONSIBLE_NON_PROOF_DISCLAIMER = (
    "Risk scores and explanations are probabilistic indicators for decision support "
    "and do not constitute definitive proof of fraud."
)

BAND_INTROS: dict[str, str] = {
    "LOW_RISK": "This posting exhibits low fraud risk with consistent structural and domain indicators.",
    "MODERATE_RISK": "This posting shows moderate risk signals that merit routine verification before applying.",
    "SUSPICIOUS": "This posting contains suspicious indicators commonly associated with deceptive recruitment.",
    "HIGH_RISK": "This posting presents high fraud risk driven by multiple strong recruitment scam signals.",
    "VERY_HIGH_RISK": "This posting presents very high fraud risk with severe indicators of recruitment scam activity.",
}


def generate_human_narrative(
    risk_score: float,
    risk_band: str,
    *,
    risk_factors: Sequence[dict[str, Any]] | None = None,
    scam_categories: Sequence[str] | None = None,
    confidence: float | None = None,
) -> dict[str, str]:
    """Generate a clear plain-English summary and responsible disclaimer for any risk band."""
    intro = BAND_INTROS.get(
        risk_band,
        "This posting was evaluated using JobGuard AI risk indicators.",
    )
    parts: list[str] = [f"{intro} (Risk Score: {round(float(risk_score), 1)}/100, Band: {risk_band})."]

    top_factors = [f.get("summary", "") for f in (risk_factors or [])[:3] if f.get("summary")]
    if top_factors:
        parts.append("Primary drivers: " + "; ".join(top_factors))

    cats = [c.replace("_", " ").title() for c in (scam_categories or [])[:3]]
    if cats:
        parts.append("Matched scam patterns: " + ", ".join(cats) + ".")

    if confidence is not None:
        parts.append(f"Model confidence: {round(float(confidence) * 100.0, 1)}%.")

    parts.append(RESPONSIBLE_NON_PROOF_DISCLAIMER)
    return {
        "human_summary": " ".join(parts),
        "disclaimer": RESPONSIBLE_NON_PROOF_DISCLAIMER,
    }
