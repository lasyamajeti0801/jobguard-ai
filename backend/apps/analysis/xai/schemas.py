"""Standardized global and local feature importance JSON schema and DRF serializers."""

from __future__ import annotations

from typing import Any, Sequence

from rest_framework import serializers


class FeatureImportanceItemSerializer(serializers.Serializer):
    feature = serializers.CharField()
    label = serializers.CharField()
    impact = serializers.FloatField()
    abs_impact = serializers.FloatField()
    direction = serializers.ChoiceField(choices=["risk_increasing", "risk_decreasing"])
    scope = serializers.ChoiceField(choices=["local", "global"])


class WaterfallStepSerializer(serializers.Serializer):
    step = serializers.CharField()
    delta = serializers.FloatField()
    cumulative = serializers.FloatField()


class FeatureImportancePayloadSerializer(serializers.Serializer):
    base_value = serializers.FloatField()
    prediction_margin = serializers.FloatField()
    local_bar_series = FeatureImportanceItemSerializer(many=True)
    global_bar_series = FeatureImportanceItemSerializer(many=True)
    waterfall_steps = WaterfallStepSerializer(many=True)


def _humanize_feature_name(raw_name: str) -> str:
    return raw_name.replace("_", " ").strip().title()


def build_feature_importance_payload(
    shap_result: dict[str, Any],
    global_importances: Sequence[dict[str, Any]] | None = None,
    max_items: int = 10,
) -> dict[str, Any]:
    """Format SHAP local drivers and global model weights into Recharts-ready JSON."""
    base_value = float(shap_result.get("base_value", 0.0))
    prediction_margin = float(shap_result.get("prediction_margin", base_value))
    raw_local = list(shap_result.get("top_features", []))[:max_items]

    local_bar_series = [
        {
            "feature": str(item["feature"]),
            "label": _humanize_feature_name(str(item["feature"])),
            "impact": round(float(item.get("shap_value", 0.0)), 6),
            "abs_impact": round(abs(float(item.get("shap_value", 0.0))), 6),
            "direction": "risk_increasing" if float(item.get("shap_value", 0.0)) >= 0 else "risk_decreasing",
            "scope": "local",
        }
        for item in raw_local
    ]

    waterfall_steps: list[dict[str, Any]] = [
        {"step": "Baseline", "delta": 0.0, "cumulative": round(base_value, 6)}
    ]
    running = base_value
    for item in local_bar_series:
        running += item["impact"]
        waterfall_steps.append(
            {
                "step": item["label"],
                "delta": item["impact"],
                "cumulative": round(running, 6),
            }
        )

    global_bar_series = [
        {
            "feature": str(g["feature"]),
            "label": _humanize_feature_name(str(g["feature"])),
            "impact": round(float(g.get("importance", 0.0)), 6),
            "abs_impact": round(abs(float(g.get("importance", 0.0))), 6),
            "direction": "risk_increasing" if float(g.get("importance", 0.0)) >= 0 else "risk_decreasing",
            "scope": "global",
        }
        for g in list(global_importances or [])[:max_items]
    ]

    payload = {
        "base_value": round(base_value, 6),
        "prediction_margin": round(prediction_margin, 6),
        "local_bar_series": local_bar_series,
        "global_bar_series": global_bar_series,
        "waterfall_steps": waterfall_steps,
    }
    serializer = FeatureImportancePayloadSerializer(data=payload)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data
