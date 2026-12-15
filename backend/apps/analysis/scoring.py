"""Configurable hybrid risk scoring engine combining multi-modal probabilities."""

from __future__ import annotations

import math
from typing import Any

DEFAULT_HYBRID_WEIGHTS: dict[str, float] = {
    "nlp_heuristic": 0.20,
    "ml_ensemble": 0.25,
    "bert_contextual": 0.20,
    "recruiter_risk": 0.15,
    "url_phishing": 0.20,
}


def compute_hybrid_risk_score(
    component_probs: dict[str, float | None],
    weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Combine available modality probabilities (0..1) into a calibrated 0-100 risk score.

    Missing or NaN components are excluded cleanly with dynamic weight renormalization.
    """
    base_weights = dict(weights or DEFAULT_HYBRID_WEIGHTS)
    valid_probs: dict[str, float] = {}
    missing_components: list[str] = []

    for key in base_weights:
        val = component_probs.get(key)
        if val is None or (isinstance(val, float) and math.isnan(val)):
            missing_components.append(key)
            continue
        valid_probs[key] = min(1.0, max(0.0, float(val)))

    # Include any extra valid component keys passed beyond defaults
    for key, val in component_probs.items():
        if key not in base_weights and val is not None and not (isinstance(val, float) and math.isnan(val)):
            valid_probs[key] = min(1.0, max(0.0, float(val)))
            base_weights[key] = 0.15

    if not valid_probs:
        return {
            "final_risk_score": 0.0,
            "final_probability": 0.0,
            "active_weights": {},
            "missing_components": sorted(set(missing_components)),
            "component_scores": {},
        }

    raw_weight_sum = sum(max(0.0, float(base_weights.get(k, 0.0))) for k in valid_probs)
    if raw_weight_sum <= 0.0:
        equal_w = 1.0 / len(valid_probs)
        active_weights = {k: equal_w for k in valid_probs}
    else:
        active_weights = {
            k: max(0.0, float(base_weights.get(k, 0.0))) / raw_weight_sum
            for k in valid_probs
        }

    final_prob = sum(active_weights[k] * valid_probs[k] for k in valid_probs)
    final_prob = min(1.0, max(0.0, float(final_prob)))

    return {
        "final_risk_score": round(final_prob * 100.0, 2),
        "final_probability": round(final_prob, 4),
        "active_weights": {k: round(v, 4) for k, v in active_weights.items()},
        "missing_components": missing_components,
        "component_scores": {k: round(v * 100.0, 2) for k, v in valid_probs.items()},
    }
