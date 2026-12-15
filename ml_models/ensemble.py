"""Weighted soft-voting ML ensemble combining LR, RF, SVM, and XGBoost pipelines."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Sequence

import joblib
import numpy as np
from sklearn.pipeline import Pipeline

from ml_models.classifiers.logistic_regression import train_logistic_regression
from ml_models.classifiers.random_forest import train_random_forest
from ml_models.classifiers.svm_classifier import train_svm
from ml_models.classifiers.xgboost_classifier import train_xgboost
from ml_models.metrics import compute_classification_metrics
from ml_models.train_ml import TrainingConfig

DEFAULT_ENSEMBLE_WEIGHTS: dict[str, float] = {
    "logreg": 0.25,
    "rf": 0.25,
    "svm": 0.20,
    "xgb": 0.30,
}


class WeightedMLEnsemble:
    """Soft-voting ensemble across traditional ML pipelines with uncertainty output."""

    def __init__(
        self,
        models: dict[str, Pipeline],
        weights: dict[str, float] | None = None,
    ) -> None:
        if not models:
            raise ValueError("WeightedMLEnsemble requires at least one fitted pipeline.")
        self.models = models
        raw_weights = weights or {k: DEFAULT_ENSEMBLE_WEIGHTS.get(k, 1.0) for k in models}
        total_w = sum(max(0.0, float(raw_weights.get(k, 0.0))) for k in models)
        if total_w <= 0.0:
            raise ValueError("Sum of positive ensemble weights must be > 0.")
        self.weights = {k: max(0.0, float(raw_weights.get(k, 0.0))) / total_w for k in models}

    def predict_proba(self, texts: Sequence[str]) -> np.ndarray:
        """Return Nx2 [p_legit, p_fraud] array using normalized weighted averaging."""
        probs = np.zeros(len(texts), dtype=float)
        for name, pipe in self.models.items():
            p_fraud = pipe.predict_proba(list(texts))[:, 1]
            probs += self.weights[name] * p_fraud
        probs = np.clip(probs, 0.0, 1.0)
        return np.column_stack([1.0 - probs, probs])

    def predict_with_breakdown(self, text: str) -> dict[str, Any]:
        """Predict fraud probability for a single posting with per-model scores and std."""
        per_model = {
            name: round(float(pipe.predict_proba([text])[0, 1]), 4)
            for name, pipe in self.models.items()
        }
        ensemble_prob = sum(self.weights[k] * per_model[k] for k in self.models)
        disagreement = float(np.std(list(per_model.values())))
        return {
            "ensemble_prob": round(float(np.clip(ensemble_prob, 0.0, 1.0)), 4),
            "per_model_probs": per_model,
            "weights": {k: round(v, 4) for k, v in self.weights.items()},
            "disagreement_std": round(disagreement, 4),
        }

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, target)
        return target

    @classmethod
    def load(cls, path: str | Path) -> "WeightedMLEnsemble":
        return joblib.load(Path(path))


def train_ml_ensemble(
    X_train: Sequence[str],
    y_train: Sequence[int],
    X_val: Sequence[str],
    y_val: Sequence[int],
    weights: dict[str, float] | None = None,
    config: TrainingConfig | None = None,
) -> dict[str, Any]:
    """Train LR, RF, SVM, XGBoost and evaluate the weighted soft-voting ensemble."""
    cfg = config or TrainingConfig()
    runs = {
        "logreg": train_logistic_regression(X_train, y_train, X_val, y_val, config=cfg),
        "rf": train_random_forest(X_train, y_train, X_val, y_val, config=cfg, n_estimators=80),
        "svm": train_svm(X_train, y_train, X_val, y_val, config=cfg),
        "xgb": train_xgboost(X_train, y_train, X_val, y_val, config=cfg, n_estimators=60),
    }
    models = {name: res["pipeline"] for name, res in runs.items()}
    ensemble = WeightedMLEnsemble(models=models, weights=weights)
    ens_probs = ensemble.predict_proba(X_val)[:, 1]
    ens_metrics = compute_classification_metrics(y_val, ens_probs, threshold=cfg.threshold)
    return {
        "ensemble": ensemble,
        "ensemble_metrics": ens_metrics,
        "base_metrics": {name: res["metrics"] for name, res in runs.items()},
    }
