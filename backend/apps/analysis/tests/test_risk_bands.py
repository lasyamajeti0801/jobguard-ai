"""Exhaustive boundary tests for configurable 5-tier risk band classifier (Task #092)."""

import pytest

from apps.analysis.risk_bands import RiskBand, ThresholdConfig, classify_risk_band


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (0, RiskBand.LOW_RISK.value),
        (20, RiskBand.LOW_RISK.value),
        (20.01, RiskBand.MODERATE_RISK.value),
        (21, RiskBand.MODERATE_RISK.value),
        (40, RiskBand.MODERATE_RISK.value),
        (41, RiskBand.SUSPICIOUS.value),
        (60, RiskBand.SUSPICIOUS.value),
        (61, RiskBand.HIGH_RISK.value),
        (80, RiskBand.HIGH_RISK.value),
        (81, RiskBand.VERY_HIGH_RISK.value),
        (100, RiskBand.VERY_HIGH_RISK.value),
    ],
)
def test_risk_band_boundaries_exhaustive(score: float, expected: str) -> None:
    assert classify_risk_band(score) == expected


def test_custom_thresholds_and_invalid_ordering_rejected() -> None:
    custom = ThresholdConfig(low_max=15, moderate_max=35, suspicious_max=55, high_max=75)
    assert classify_risk_band(18, thresholds=custom) == RiskBand.MODERATE_RISK.value
    assert classify_risk_band(76, thresholds=custom) == RiskBand.VERY_HIGH_RISK.value

    with pytest.raises(ValueError):
        ThresholdConfig(low_max=40, moderate_max=30, suspicious_max=60, high_max=80)
