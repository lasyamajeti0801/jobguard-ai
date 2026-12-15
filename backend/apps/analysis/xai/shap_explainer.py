"""SHAP feature importance explainer for linear/tree/structural fraud predictors."""

from __future__ import annotations

from typing import Any, Callable, Sequence

import numpy as np


def compute_linear_shap_values(
    coef: Sequence[float] | np.ndarray,
    intercept: float,
    x_sample: Sequence[float] | np.ndarray,
    background_mean: Sequence[float] | np.ndarray,
    feature_names: Sequence[str],
    top_k: int = 10,
) -> dict[str, Any]:
    """Compute exact Shapley attributions for a linear model: phi_i = w_i * (x_i - E[x_i])."""
    w = np.asarray(coef, dtype=float)
    x = np.asarray(x_sample, dtype=float)
    bg = np.asarray(background_mean, dtype=float)
    if not (len(w) == len(x) == len(bg) == len(feature_names)):
        raise ValueError("coef, x_sample, background_mean, and feature_names must have equal length.")

    shap_vals = w * (x - bg)
    base_value = float(intercept + np.dot(w, bg))
    prediction_margin = float(intercept + np.dot(w, x))

    contributions = [
        {
            "feature": str(name),
            "value": round(float(val), 4),
            "shap_value": round(float(sv), 6),
            "direction": "risk_increasing" if sv >= 0 else "risk_decreasing",
        }
        for name, val, sv in zip(feature_names, x, shap_vals)
    ]
    contributions.sort(key=lambda item: abs(item["shap_value"]), reverse=True)

    return {
        "explainer_backend": "exact_linear_shap",
        "base_value": round(base_value, 6),
        "prediction_margin": round(prediction_margin, 6),
        "shap_sum": round(float(base_value + np.sum(shap_vals)), 6),
        "top_features": contributions[:top_k],
        "positive_drivers": [c for c in contributions if c["shap_value"] > 0][:top_k],
        "negative_drivers": [c for c in contributions if c["shap_value"] < 0][:top_k],
    }


def explain_tabular_prediction(
    model_or_predict_fn: Any,
    x_sample: Sequence[float] | np.ndarray,
    background: Sequence[Sequence[float]] | np.ndarray,
    feature_names: Sequence[str],
    top_k: int = 10,
) -> dict[str, Any]:
    """Compute SHAP attributions using shap when available, linear exact, or baseline occlusion."""
    x = np.asarray(x_sample, dtype=float)
    bg_arr = np.asarray(background, dtype=float)
    if bg_arr.ndim == 1:
        bg_arr = bg_arr.reshape(1, -1)
    bg_mean = np.mean(bg_arr, axis=0)

    if hasattr(model_or_predict_fn, "coef_") and hasattr(model_or_predict_fn, "intercept_"):
        coef = np.asarray(model_or_predict_fn.coef_, dtype=float).ravel()
        intercept = float(np.asarray(model_or_predict_fn.intercept_, dtype=float).ravel()[0])
        return compute_linear_shap_values(coef, intercept, x, bg_mean, feature_names, top_k=top_k)

    try:
        import shap  # type: ignore

        explainer = shap.Explainer(model_or_predict_fn, bg_arr)
        exp = explainer(x.reshape(1, -1))
        vals = np.asarray(exp.values[0], dtype=float).ravel()
        base = float(np.asarray(exp.base_values).ravel()[0])
        backend = "shap_library"
    except Exception:
        predict_fn: Callable[[np.ndarray], np.ndarray] = (
            (lambda arr: model_or_predict_fn.predict_proba(arr)[:, 1])
            if hasattr(model_or_predict_fn, "predict_proba")
            else model_or_predict_fn
        )
        base = float(predict_fn(bg_mean.reshape(1, -1))[0])
        pred = float(predict_fn(x.reshape(1, -1))[0])
        raw_diffs = np.zeros(len(x), dtype=float)
        for idx in range(len(x)):
            perturbed = bg_mean.copy()
            perturbed[idx] = x[idx]
            raw_diffs[idx] = float(predict_fn(perturbed.reshape(1, -1))[0]) - base
        diff_sum = float(np.sum(raw_diffs))
        if abs(diff_sum) > 1e-9:
            vals = raw_diffs * ((pred - base) / diff_sum)
        else:
            vals = raw_diffs
        backend = "baseline_additive_shap"

    contributions = [
        {
            "feature": str(name),
            "value": round(float(val), 4),
            "shap_value": round(float(sv), 6),
            "direction": "risk_increasing" if sv >= 0 else "risk_decreasing",
        }
        for name, val, sv in zip(feature_names, x, vals)
    ]
    contributions.sort(key=lambda item: abs(item["shap_value"]), reverse=True)
    return {
        "explainer_backend": backend,
        "base_value": round(base, 6),
        "prediction_margin": round(float(base + np.sum(vals)), 6),
        "shap_sum": round(float(base + np.sum(vals)), 6),
        "top_features": contributions[:top_k],
        "positive_drivers": [c for c in contributions if c["shap_value"] > 0][:top_k],
        "negative_drivers": [c for c in contributions if c["shap_value"] < 0][:top_k],
    }
