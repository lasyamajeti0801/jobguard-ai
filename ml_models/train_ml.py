"""Core Scikit-learn training and evaluation pipeline for JobGuard AI."""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Sequence

import joblib
from sklearn.base import BaseEstimator
from sklearn.pipeline import Pipeline

from ml_models.features import build_feature_union
from ml_models.metrics import compute_classification_metrics


@dataclass(frozen=True)
class TrainingConfig:
    """Reproducible training configuration."""

    random_state: int = 42
    max_features: int = 5000
    ngram_range: tuple[int, int] = (1, 2)
    min_df: int = 1
    threshold: float = 0.5

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def build_ml_pipeline(classifier: BaseEstimator, config: TrainingConfig | None = None) -> Pipeline:
    """Assemble end-to-end Pipeline combining unified features and estimator."""
    cfg = config or TrainingConfig()
    features = build_feature_union(
        max_features=cfg.max_features,
        ngram_range=cfg.ngram_range,
        min_df=cfg.min_df,
    )
    return Pipeline(steps=[("features", features), ("classifier", classifier)])


def train_and_evaluate(
    classifier: BaseEstimator,
    X_train: Sequence[str],
    y_train: Sequence[int],
    X_val: Sequence[str],
    y_val: Sequence[int],
    config: TrainingConfig | None = None,
) -> dict[str, Any]:
    """Fit pipeline strictly on training split and evaluate probabilities on validation split."""
    cfg = config or TrainingConfig()
    pipeline = build_ml_pipeline(classifier=classifier, config=cfg)
    pipeline.fit(list(X_train), list(y_train))

    val_probs = pipeline.predict_proba(list(X_val))[:, 1]
    metrics = compute_classification_metrics(y_val, val_probs, threshold=cfg.threshold)
    return {
        "pipeline": pipeline,
        "metrics": metrics,
        "config": cfg.to_dict(),
    }


def save_model_artifact(pipeline: Pipeline, path: str | Path) -> Path:
    """Persist fitted ML pipeline via joblib."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, target)
    return target


def load_model_artifact(path: str | Path) -> Pipeline:
    """Load persisted ML pipeline from joblib file."""
    return joblib.load(Path(path))
