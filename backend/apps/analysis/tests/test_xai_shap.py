"""Unit tests for SHAP tabular feature importance explainer (Task #081)."""

import numpy as np
from sklearn.linear_model import LogisticRegression

from apps.analysis.xai.shap_explainer import compute_linear_shap_values, explain_tabular_prediction


def test_linear_shap_values_add_coherently_to_prediction_margin() -> None:
    X = np.array(
        [
            [1.0, 1.0, 0.1],
            [1.0, 0.8, 0.2],
            [0.0, 0.0, 0.9],
            [0.0, 0.1, 0.85],
        ]
    )
    y = np.array([1, 1, 0, 0])
    clf = LogisticRegression(random_state=42).fit(X, y)
    names = ["advance_fee_cue", "free_webmail_hr", "completeness_score"]

    res = explain_tabular_prediction(clf, X[0], X, names, top_k=3)
    assert abs(res["shap_sum"] - res["prediction_margin"]) < 1e-5
    assert len(res["top_features"]) == 3
    assert len(res["positive_drivers"]) >= 1

    mixed = explain_tabular_prediction(clf, np.array([1.0, 0.0, 0.9]), X, names, top_k=3)
    assert abs(mixed["shap_sum"] - mixed["prediction_margin"]) < 1e-5
    assert len(mixed["positive_drivers"]) >= 1
    assert len(mixed["negative_drivers"]) >= 1

    # Direct formula check
    direct = compute_linear_shap_values(
        clf.coef_[0], float(clf.intercept_[0]), X[0], X.mean(axis=0), names
    )
    assert abs(direct["shap_sum"] - direct["prediction_margin"]) < 1e-5
