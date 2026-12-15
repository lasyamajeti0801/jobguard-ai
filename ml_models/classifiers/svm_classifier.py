"""Calibrated Support Vector Machine (LinearSVC) classifier."""

from __future__ import annotations

from typing import Any, Sequence

from sklearn.calibration import CalibratedClassifierCV
from sklearn.svm import LinearSVC

from ml_models.train_ml import TrainingConfig, train_and_evaluate


def build_calibrated_svm(
    C: float = 1.0,
    class_weight: str | dict[int, float] | None = "balanced",
    cv: int = 3,
    random_state: int = 42,
    max_iter: int = 3000,
) -> CalibratedClassifierCV:
    """Wrap LinearSVC with Platt sigmoid calibration for [0, 1] probabilities."""
    base_svc = LinearSVC(
        C=C,
        class_weight=class_weight,
        random_state=random_state,
        max_iter=max_iter,
    )
    return CalibratedClassifierCV(estimator=base_svc, method="sigmoid", cv=cv)


def train_svm(
    X_train: Sequence[str],
    y_train: Sequence[int],
    X_val: Sequence[str],
    y_val: Sequence[int],
    config: TrainingConfig | None = None,
    C: float = 1.0,
    cv: int = 3,
) -> dict[str, Any]:
    """Train calibrated SVM pipeline and return metrics."""
    cfg = config or TrainingConfig()
    min_class_count = min(list(y_train).count(0), list(y_train).count(1))
    effective_cv = max(2, min(cv, min_class_count))
    estimator = build_calibrated_svm(C=C, cv=effective_cv, random_state=cfg.random_state)
    return train_and_evaluate(estimator, X_train, y_train, X_val, y_val, config=cfg)
