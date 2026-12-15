"""Model confidence and prediction uncertainty estimator (entropy, disagreement, coverage)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

EXPECTED_MODALITIES: tuple[str, ...] = (
    "nlp_heuristic",
    "ml_ensemble",
    "bert_contextual",
    "recruiter_risk",
    "url_phishing",
)


def binary_predictive_entropy(prob: float) -> float:
    """Compute normalized binary Shannon entropy in [0.0, 1.0]."""
    p = min(1.0 - 1e-9, max(1e-9, float(prob)))
    entropy = -(p * math.log2(p) + (1.0 - p) * math.log2(1.0 - p))
    return round(min(1.0, max(0.0, entropy)), 4)


def estimate_confidence_and_uncertainty(
    component_probs: dict[str, float | None],
    *,
    final_prob: float | None = None,
    expected_modalities: tuple[str, ...] = EXPECTED_MODALITIES,
) -> dict[str, Any]:
    """Combine predictive entropy, inter-model disagreement, and missing-modality penalties."""
    active_values = [
        min(1.0, max(0.0, float(v)))
        for k, v in component_probs.items()
        if v is not None
    ]
    missing = [m for m in expected_modalities if component_probs.get(m) is None]
    coverage_ratio = (len(expected_modalities) - len(missing)) / max(1, len(expected_modalities))

    if not active_values:
        return {
            "confidence": 0.0,
            "uncertainty": 1.0,
            "predictive_entropy": 1.0,
            "disagreement_std": 0.0,
            "missing_modalities": missing,
            "modality_coverage_ratio": 0.0,
        }

    p_center = float(final_prob) if final_prob is not None else float(np.mean(active_values))
    entropy = binary_predictive_entropy(p_center)
    disagreement = float(np.std(active_values)) if len(active_values) > 1 else 0.0
    missing_penalty = 0.30 * (1.0 - coverage_ratio)

    raw_uncertainty = 0.45 * entropy + 0.35 * min(1.0, disagreement * 2.0) + missing_penalty
    uncertainty = round(min(1.0, max(0.0, raw_uncertainty)), 4)
    confidence = round(1.0 - uncertainty, 4)

    return {
        "confidence": confidence,
        "uncertainty": uncertainty,
        "predictive_entropy": entropy,
        "disagreement_std": round(disagreement, 4),
        "missing_modalities": missing,
        "modality_coverage_ratio": round(coverage_ratio, 4),
    }
