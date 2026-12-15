"""Unit tests for global & local feature importance API schema (Task #083)."""

from apps.analysis.xai.schemas import (
    FeatureImportancePayloadSerializer,
    build_feature_importance_payload,
)


def test_feature_importance_payload_validates_with_drf_serializer() -> None:
    shap_res = {
        "base_value": -0.25,
        "prediction_margin": 1.15,
        "top_features": [
            {"feature": "advance_fee_phrase", "shap_value": 0.95},
            {"feature": "free_webmail_hr", "shap_value": 0.45},
        ],
    }
    global_imp = [
        {"feature": "advance_fee_phrase", "importance": 0.42},
        {"feature": "completeness_score", "importance": -0.31},
    ]

    payload = build_feature_importance_payload(shap_res, global_importances=global_imp)
    ser = FeatureImportancePayloadSerializer(data=payload)
    assert ser.is_valid() is True
    assert payload["local_bar_series"][0]["label"] == "Advance Fee Phrase"
    assert payload["waterfall_steps"][0]["step"] == "Baseline"
    assert abs(payload["waterfall_steps"][-1]["cumulative"] - 1.15) < 1e-6
    assert payload["global_bar_series"][1]["direction"] == "risk_decreasing"
