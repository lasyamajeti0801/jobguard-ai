"""Unit tests for configurable hybrid risk scoring engine (Task #091)."""

import math

from apps.analysis.scoring import compute_hybrid_risk_score


def test_hybrid_scoring_renormalizes_missing_and_nan_components() -> None:
    full = compute_hybrid_risk_score(
        {
            "nlp_heuristic": 0.80,
            "ml_ensemble": 0.90,
            "bert_contextual": 0.85,
            "recruiter_risk": 0.70,
            "url_phishing": 0.80,
        }
    )
    assert abs(sum(full["active_weights"].values()) - 1.0) < 1e-3
    assert full["missing_components"] == []
    assert 80.0 <= full["final_risk_score"] <= 85.0

    # Missing bert + recruiter + NaN url should renormalize cleanly without NaN
    partial = compute_hybrid_risk_score(
        {
            "nlp_heuristic": 0.80,
            "ml_ensemble": 0.80,
            "bert_contextual": None,
            "recruiter_risk": None,
            "url_phishing": float("nan"),
        }
    )
    assert not math.isnan(partial["final_risk_score"])
    assert partial["final_risk_score"] == 80.0
    assert abs(sum(partial["active_weights"].values()) - 1.0) < 1e-3
    assert set(partial["missing_components"]) == {"bert_contextual", "recruiter_risk", "url_phishing"}

    # All missing returns deterministic 0.0 without ZeroDivisionError
    empty = compute_hybrid_risk_score({"nlp_heuristic": None, "ml_ensemble": None})
    assert empty["final_risk_score"] == 0.0
