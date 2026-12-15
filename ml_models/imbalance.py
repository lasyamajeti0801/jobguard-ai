"""Leakage-free class imbalance handling comparison (class weights vs fold-only SMOTE)."""

from __future__ import annotations

from typing import Any, Sequence

from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline

from ml_models.classifiers.logistic_regression import build_logistic_regression
from ml_models.features import build_feature_union
from ml_models.metrics import compute_classification_metrics
from ml_models.train_ml import TrainingConfig


def compare_imbalance_strategies(
    X_train: Sequence[str],
    y_train: Sequence[int],
    X_val: Sequence[str],
    y_val: Sequence[int],
    config: TrainingConfig | None = None,
) -> dict[str, Any]:
    """Compare baseline, class-weighted, and training-only SMOTE pipelines without validation leakage."""
    cfg = config or TrainingConfig()
    min_pos = sum(1 for y in y_train if y == 1)
    k_neighbors = max(1, min(5, min_pos - 1))

    strategies = {
        "unweighted": ImbPipeline(
            steps=[
                (
                    "features",
                    build_feature_union(
                        max_features=cfg.max_features,
                        ngram_range=cfg.ngram_range,
                        min_df=cfg.min_df,
                    ),
                ),
                ("classifier", build_logistic_regression(class_weight=None, random_state=cfg.random_state)),
            ]
        ),
        "class_weight_balanced": ImbPipeline(
            steps=[
                (
                    "features",
                    build_feature_union(
                        max_features=cfg.max_features,
                        ngram_range=cfg.ngram_range,
                        min_df=cfg.min_df,
                    ),
                ),
                ("classifier", build_logistic_regression(class_weight="balanced", random_state=cfg.random_state)),
            ]
        ),
        "smote_train_only": ImbPipeline(
            steps=[
                (
                    "features",
                    build_feature_union(
                        max_features=cfg.max_features,
                        ngram_range=cfg.ngram_range,
                        min_df=cfg.min_df,
                    ),
                ),
                ("smote", SMOTE(k_neighbors=k_neighbors, random_state=cfg.random_state)),
                ("classifier", build_logistic_regression(class_weight=None, random_state=cfg.random_state)),
            ]
        ),
    }

    comparison: dict[str, Any] = {}
    for name, pipe in strategies.items():
        pipe.fit(list(X_train), list(y_train))
        # predict_proba bypasses SMOTE sampler cleanly so validation split is untouched
        val_probs = pipe.predict_proba(list(X_val))[:, 1]
        assert len(val_probs) == len(y_val), "Validation sample count must remain unchanged."
        comparison[name] = {
            "val_sample_count": len(y_val),
            "metrics": compute_classification_metrics(y_val, val_probs, threshold=cfg.threshold),
        }

    return comparison
