"""Unit tests for confidence and prediction uncertainty estimator (Task #086)."""

from apps.analysis.xai.uncertainty import estimate_confidence_and_uncertainty


def test_disagreement_and_missing_modalities_raise_uncertainty() -> None:
    agreed_full = estimate_confidence_and_uncertainty(
        {
            "nlp_heuristic": 0.92,
            "ml_ensemble": 0.90,
            "bert_contextual": 0.91,
            "recruiter_risk": 0.88,
            "url_phishing": 0.89,
        },
        final_prob=0.90,
    )
    disagreed_partial = estimate_confidence_and_uncertainty(
        {
            "nlp_heuristic": 0.95,
            "ml_ensemble": 0.15,
            "bert_contextual": None,
            "recruiter_risk": None,
            "url_phishing": 0.50,
        },
        final_prob=0.53,
    )

    assert agreed_full["confidence"] > disagreed_partial["confidence"]
    assert disagreed_partial["uncertainty"] > agreed_full["uncertainty"]
    assert disagreed_partial["disagreement_std"] > agreed_full["disagreement_std"]
    assert disagreed_partial["missing_modalities"] == ["bert_contextual", "recruiter_risk"]
    assert abs((agreed_full["confidence"] + agreed_full["uncertainty"]) - 1.0) < 1e-4
