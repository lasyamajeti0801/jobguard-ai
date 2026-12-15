"""Unit tests for LIME local text attribution service (Task #082)."""

import numpy as np

from apps.analysis.xai.lime_explainer import LimeTextAttributionService


def _mock_fraud_predict_proba(texts: list[str]) -> np.ndarray:
    scam_terms = {"wire", "fee", "telegram", "urgent", "ssn"}
    out = []
    for t in texts:
        words = set(t.lower().split())
        hits = len(words & scam_terms)
        p = min(0.98, 0.1 + 0.25 * hits)
        out.append([1.0 - p, p])
    return np.asarray(out, dtype=float)


def test_lime_text_explainer_bounded_runtime_and_caching() -> None:
    svc = LimeTextAttributionService(num_samples=40, max_seconds=2.0)
    text = "URGENT pay wire fee via Telegram and send SSN today"

    first = svc.explain(text, _mock_fraud_predict_proba, analysis_id="analysis-123", num_features=5)
    assert first["cached"] is False
    assert first["elapsed_ms"] < 2000.0
    assert len(first["token_weights"]) == 5
    top_tokens = {item["token"] for item in first["token_weights"]}
    assert len(top_tokens & {"wire", "fee", "telegram", "urgent", "ssn"}) >= 2

    second = svc.explain(text, _mock_fraud_predict_proba, analysis_id="analysis-123", num_features=5)
    assert second["cached"] is True
    assert second["token_weights"] == first["token_weights"]
