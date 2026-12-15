"""Configurable 5-tier fraud risk band classifier."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum


class RiskBand(StrEnum):
    """Standard 5-tier JobGuard AI risk classification bands."""

    LOW_RISK = "LOW_RISK"
    MODERATE_RISK = "MODERATE_RISK"
    SUSPICIOUS = "SUSPICIOUS"
    HIGH_RISK = "HIGH_RISK"
    VERY_HIGH_RISK = "VERY_HIGH_RISK"


@dataclass(frozen=True)
class ThresholdConfig:
    """Monotonically increasing upper bounds for risk bands on [0, 100]."""

    low_max: float = 20.0
    moderate_max: float = 40.0
    suspicious_max: float = 60.0
    high_max: float = 80.0

    def __post_init__(self) -> None:
        bounds = (self.low_max, self.moderate_max, self.suspicious_max, self.high_max)
        if not (0.0 < bounds[0] < bounds[1] < bounds[2] < bounds[3] < 100.0):
            raise ValueError(
                "Thresholds must satisfy 0 < low_max < moderate_max < suspicious_max < high_max < 100."
            )

    def to_dict(self) -> dict[str, float]:
        return asdict(self)


def classify_risk_band(score: float, thresholds: ThresholdConfig | None = None) -> str:
    """Map a 0-100 risk score onto Low (0-20), Moderate (21-40), Suspicious (41-60), High (61-80), Very High (81-100)."""
    cfg = thresholds or ThresholdConfig()
    clamped = min(100.0, max(0.0, float(score)))
    if clamped <= cfg.low_max:
        return RiskBand.LOW_RISK.value
    if clamped <= cfg.moderate_max:
        return RiskBand.MODERATE_RISK.value
    if clamped <= cfg.suspicious_max:
        return RiskBand.SUSPICIOUS.value
    if clamped <= cfg.high_max:
        return RiskBand.HIGH_RISK.value
    return RiskBand.VERY_HIGH_RISK.value
