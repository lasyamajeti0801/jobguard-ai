"""Stratified K-Fold cross-validation evaluator across traditional ML models."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

import numpy as np
from sklearn.model_selection import StratifiedKFold

from ml_models.classifiers.logistic_regression import build_logistic_regression
from ml_models.classifiers.random_forest import build_random_forest
from ml_models.classifiers.svm_classifier import build_calibrated_svm
from ml_models.classifiers.xgboost_classifier import build_xgboost_classifier, compute_scale_pos_weight
from ml_models.train_ml import TrainingConfig, train_and_evaluate

SCALAR_METRICS = ("accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc")


def _build_estimator(name: str, y_fold_train: Sequence[int], random_state: int):
    if name == "logreg":
        return build_logistic_regression(random_state=random_state)
    if name == "rf":
        return build_random_forest(n_estimators=80, random_state=random_state)
    if name == "svm":
        min_cls = min(list(y_fold_train).count(0), list(y_fold_train).count(1))
        return build_calibrated_svm(cv=max(2, min(3, min_cls)), random_state=random_state)
    if name == "xgb":
        return build_xgboost_classifier(
            n_estimators=60,
            scale_pos_weight=compute_scale_pos_weight(y_fold_train),
            random_state=random_state,
        )
    raise ValueError(f"Unsupported model '{name}'.")


def run_stratified_cv(
    X: Sequence[str],
    y: Sequence[int],
    model_names: Sequence[str] = ("logreg", "rf", "svm", "xgb"),
    n_splits: int = 5,
    config: TrainingConfig | None = None,
    json_path: str | Path | None = None,
    md_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run stratified K-fold cross-validation and report mean +/- std across metrics."""
    cfg = config or TrainingConfig()
    texts = list(X)
    labels = list(y)
    min_cls = min(labels.count(0), labels.count(1))
    effective_splits = max(2, min(n_splits, min_cls))
    splitter = StratifiedKFold(n_splits=effective_splits, shuffle=True, random_state=cfg.random_state)
    folds = list(splitter.split(texts, labels))

    results: dict[str, Any] = {"n_splits": effective_splits, "models": {}}

    for name in model_names:
        fold_metrics: list[dict[str, Any]] = []
        for train_idx, val_idx in folds:
            x_tr = [texts[i] for i in train_idx]
            y_tr = [labels[i] for i in train_idx]
            x_va = [texts[i] for i in val_idx]
            y_va = [labels[i] for i in val_idx]

            est = _build_estimator(name, y_tr, cfg.random_state)
            res = train_and_evaluate(est, x_tr, y_tr, x_va, y_va, config=cfg)
            fold_metrics.append(res["metrics"])

        summary: dict[str, dict[str, float]] = {}
        for metric in SCALAR_METRICS:
            vals = [float(fm[metric]) for fm in fold_metrics]
            summary[metric] = {
                "mean": round(float(np.mean(vals)), 4),
                "std": round(float(np.std(vals)), 4),
            }

        results["models"][name] = {
            "summary": summary,
            "folds": fold_metrics,
        }

    if json_path is not None:
        target = Path(json_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(results, indent=2), encoding="utf-8")

    if md_path is not None:
        md_lines = [
            f"# Stratified {effective_splits}-Fold Cross-Validation Summary",
            "",
            "| Model | Accuracy | Precision | Recall | F1 | ROC-AUC | PR-AUC |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
        ]
        for name, data in results["models"].items():
            s = data["summary"]
            cells = [f"{s[m]['mean']:.4f} ± {s[m]['std']:.4f}" for m in SCALAR_METRICS]
            md_lines.append(f"| `{name}` | " + " | ".join(cells) + " |")
        target_md = Path(md_path)
        target_md.parent.mkdir(parents=True, exist_ok=True)
        target_md.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    return results
