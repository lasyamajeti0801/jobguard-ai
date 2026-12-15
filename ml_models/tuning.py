"""Stratified Grid/Randomized hyperparameter tuning optimizing validation PR-AUC."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

from sklearn.model_selection import GridSearchCV, RandomizedSearchCV, StratifiedKFold

from ml_models.classifiers.logistic_regression import build_logistic_regression
from ml_models.classifiers.random_forest import build_random_forest
from ml_models.classifiers.xgboost_classifier import build_xgboost_classifier, compute_scale_pos_weight
from ml_models.train_ml import TrainingConfig, build_ml_pipeline

DEFAULT_PARAM_GRIDS: dict[str, dict[str, list[Any]]] = {
    "logreg": {
        "classifier__alpha": [0.1, 1.0, 5.0],
    },
    "rf": {
        "classifier__n_estimators": [50, 100],
        "classifier__max_depth": [None, 8],
    },
    "xgb": {
        "classifier__n_estimators": [50, 100],
        "classifier__max_depth": [3, 5],
        "classifier__learning_rate": [0.05, 0.1],
    },
}


def _estimator_for(model_name: str, y_train: Sequence[int], random_state: int):
    if model_name == "logreg":
        return build_logistic_regression(random_state=random_state)
    if model_name == "rf":
        return build_random_forest(random_state=random_state)
    if model_name == "xgb":
        return build_xgboost_classifier(
            scale_pos_weight=compute_scale_pos_weight(y_train),
            random_state=random_state,
        )
    raise ValueError(f"Unsupported model_name '{model_name}'. Choose from logreg, rf, xgb.")


def tune_classifier(
    model_name: str,
    X_train: Sequence[str],
    y_train: Sequence[int],
    param_grid: dict[str, list[Any]] | None = None,
    cv: int = 3,
    n_iter: int = 4,
    search_type: str = "grid",
    scoring: str = "average_precision",
    config: TrainingConfig | None = None,
    output_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run stratified CV hyperparameter tuning and persist CV summary."""
    cfg = config or TrainingConfig()
    estimator = _estimator_for(model_name, y_train, cfg.random_state)
    pipeline = build_ml_pipeline(estimator, config=cfg)
    grid = param_grid or DEFAULT_PARAM_GRIDS[model_name]

    min_class = min(list(y_train).count(0), list(y_train).count(1))
    effective_cv = max(2, min(cv, min_class))
    splitter = StratifiedKFold(n_splits=effective_cv, shuffle=True, random_state=cfg.random_state)

    if search_type == "random":
        search = RandomizedSearchCV(
            pipeline,
            param_distributions=grid,
            n_iter=n_iter,
            scoring=scoring,
            cv=splitter,
            random_state=cfg.random_state,
            n_jobs=1,
        )
    else:
        search = GridSearchCV(
            pipeline,
            param_grid=grid,
            scoring=scoring,
            cv=splitter,
            n_jobs=1,
        )

    search.fit(list(X_train), list(y_train))

    cv_rows = [
        {
            "params": {k: str(v) for k, v in params.items()},
            "mean_test_score": round(float(mean_score), 4),
            "std_test_score": round(float(std_score), 4),
            "rank": int(rank),
        }
        for params, mean_score, std_score, rank in zip(
            search.cv_results_["params"],
            search.cv_results_["mean_test_score"],
            search.cv_results_["std_test_score"],
            search.cv_results_["rank_test_score"],
        )
    ]

    summary = {
        "model_name": model_name,
        "scoring": scoring,
        "best_score": round(float(search.best_score_), 4),
        "best_params": {k: v for k, v in search.best_params_.items()},
        "cv_results": sorted(cv_rows, key=lambda r: r["rank"]),
    }

    if output_path is not None:
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    return {"best_estimator": search.best_estimator_, "summary": summary}
