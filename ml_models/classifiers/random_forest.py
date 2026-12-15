"""Random Forest classifier and Gini feature importance exporter."""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline

from ml_models.train_ml import TrainingConfig, train_and_evaluate


def build_random_forest(
    n_estimators: int = 150,
    max_depth: int | None = None,
    class_weight: str | dict[int, float] | None = "balanced_subsample",
    random_state: int = 42,
    n_jobs: int = 1,
) -> RandomForestClassifier:
    """Create a class-balanced Random Forest classifier."""
    return RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        class_weight=class_weight,
        random_state=random_state,
        n_jobs=n_jobs,
    )


def extract_rf_feature_importances(pipeline: Pipeline, top_k: int = 15) -> list[dict[str, Any]]:
    """Export top Gini feature importances from fitted Random Forest pipeline."""
    features = pipeline.named_steps["features"]
    clf: RandomForestClassifier = pipeline.named_steps["classifier"]
    names = list(features.get_feature_names_out())
    importances = clf.feature_importances_
    top_idx = np.argsort(importances)[::-1][:top_k]
    return [
        {"feature": str(names[i]), "importance": round(float(importances[i]), 5)}
        for i in top_idx
        if importances[i] > 0.0
    ]


def train_random_forest(
    X_train: Sequence[str],
    y_train: Sequence[int],
    X_val: Sequence[str],
    y_val: Sequence[int],
    config: TrainingConfig | None = None,
    n_estimators: int = 150,
    max_depth: int | None = None,
) -> dict[str, Any]:
    """Train Random Forest pipeline and return metrics plus feature importances."""
    cfg = config or TrainingConfig()
    estimator = build_random_forest(
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=cfg.random_state,
    )
    result = train_and_evaluate(estimator, X_train, y_train, X_val, y_val, config=cfg)
    result["feature_importances"] = extract_rf_feature_importances(result["pipeline"])
    return result
