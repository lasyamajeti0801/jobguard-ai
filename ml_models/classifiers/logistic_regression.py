"""Logistic Regression baseline classifier with coefficient interpretability."""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from ml_models.train_ml import TrainingConfig, train_and_evaluate


def build_logistic_regression(
    C: float = 1.0,
    class_weight: str | dict[int, float] | None = "balanced",
    random_state: int = 42,
    max_iter: int = 1000,
) -> LogisticRegression:
    """Create a class-balanced Logistic Regression estimator."""
    return LogisticRegression(
        alpha=1.0 / C,
        class_weight=class_weight,
        random_state=random_state,
        max_iter=max_iter,
    )


def extract_top_coefficients(pipeline: Pipeline, top_k: int = 10) -> dict[str, list[dict[str, Any]]]:
    """Extract top positive (fraud-indicative) and negative (legit-indicative) feature weights."""
    features = pipeline.named_steps["features"]
    clf: LogisticRegression = pipeline.named_steps["classifier"]
    names = list(features.get_feature_names_out())
    coefs = clf.coef_[0]

    top_pos_idx = np.argsort(coefs)[::-1][:top_k]
    top_neg_idx = np.argsort(coefs)[:top_k]
    return {
        "fraud_drivers": [
            {"feature": str(names[i]), "weight": round(float(coefs[i]), 4)}
            for i in top_pos_idx
        ],
        "legit_drivers": [
            {"feature": str(names[i]), "weight": round(float(coefs[i]), 4)}
            for i in top_neg_idx
        ],
    }


def train_logistic_regression(
    X_train: Sequence[str],
    y_train: Sequence[int],
    X_val: Sequence[str],
    y_val: Sequence[int],
    config: TrainingConfig | None = None,
    C: float = 1.0,
) -> dict[str, Any]:
    """Train Logistic Regression pipeline and return metrics plus interpretable coefficients."""
    cfg = config or TrainingConfig()
    estimator = build_logistic_regression(C=C, random_state=cfg.random_state)
    result = train_and_evaluate(estimator, X_train, y_train, X_val, y_val, config=cfg)
    result["top_coefficients"] = extract_top_coefficients(result["pipeline"])
    return result
