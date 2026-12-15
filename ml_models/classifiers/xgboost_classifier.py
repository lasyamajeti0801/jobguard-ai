"""XGBoost gradient boosted classifier tuned for imbalanced fraud detection."""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from ml_models.train_ml import TrainingConfig, train_and_evaluate


def compute_scale_pos_weight(y_train: Sequence[int]) -> float:
    """Compute negative-to-positive ratio for class imbalance weighting."""
    labels = list(y_train)
    pos = sum(1 for y in labels if y == 1)
    neg = sum(1 for y in labels if y == 0)
    if pos == 0:
        return 1.0
    return round(neg / pos, 4)


def build_xgboost_classifier(
    n_estimators: int = 120,
    max_depth: int = 4,
    learning_rate: float = 0.1,
    scale_pos_weight: float = 1.0,
    random_state: int = 42,
) -> XGBClassifier:
    """Create an XGBoost binary classifier with PR-AUC optimization metric."""
    return XGBClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        learning_rate=learning_rate,
        scale_pos_weight=scale_pos_weight,
        eval_metric="aucpr",
        tree_method="hist",
        random_state=random_state,
        n_jobs=1,
    )


def extract_xgb_feature_importances(pipeline: Pipeline, top_k: int = 15) -> list[dict[str, Any]]:
    """Export top XGBoost feature importances."""
    features = pipeline.named_steps["features"]
    clf: XGBClassifier = pipeline.named_steps["classifier"]
    names = list(features.get_feature_names_out())
    importances = clf.feature_importances_
    top_idx = np.argsort(importances)[::-1][:top_k]
    return [
        {"feature": str(names[i]), "importance": round(float(importances[i]), 5)}
        for i in top_idx
        if importances[i] > 0.0
    ]


def train_xgboost(
    X_train: Sequence[str],
    y_train: Sequence[int],
    X_val: Sequence[str],
    y_val: Sequence[int],
    config: TrainingConfig | None = None,
    n_estimators: int = 120,
    max_depth: int = 4,
    learning_rate: float = 0.1,
) -> dict[str, Any]:
    """Train XGBoost pipeline with dynamic scale_pos_weight and return metrics."""
    cfg = config or TrainingConfig()
    spw = compute_scale_pos_weight(y_train)
    estimator = build_xgboost_classifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        learning_rate=learning_rate,
        scale_pos_weight=spw,
        random_state=cfg.random_state,
    )
    result = train_and_evaluate(estimator, X_train, y_train, X_val, y_val, config=cfg)
    result["scale_pos_weight"] = spw
    result["feature_importances"] = extract_xgb_feature_importances(result["pipeline"])
    return result
