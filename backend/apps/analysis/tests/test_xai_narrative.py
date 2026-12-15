"""Unit tests for human-readable NLG explanation generator (Task #087)."""

from apps.analysis.xai.narrative import (
    BAND_INTROS,
    RESPONSIBLE_NON_PROOF_DISCLAIMER,
    generate_human_narrative,
)


def test_narrative_covers_all_five_risk_bands_with_disclaimer() -> None:
    scores = {
        "LOW_RISK": 10.0,
        "MODERATE_RISK": 32.0,
        "SUSPICIOUS": 51.0,
        "HIGH_RISK": 72.0,
        "VERY_HIGH_RISK": 92.0,
    }
    for band, score in scores.items():
        res = generate_human_narrative(
            risk_score=score,
            risk_band=band,
            risk_factors=[{"summary": "Requests upfront payment via wire transfer."}] if score > 40 else [],
            scam_categories=["ADVANCE_PAYMENT_REQUEST"] if score > 40 else [],
            confidence=0.88,
        )
        summary = res["human_summary"]
        assert BAND_INTROS[band] in summary
        assert band in summary
        assert RESPONSIBLE_NON_PROOF_DISCLAIMER in summary
        assert "not constitute definitive proof" in res["disclaimer"].lower()
