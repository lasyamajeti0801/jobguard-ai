"""Feature selection (Chi-squared, Mutual Information, SelectFromModel) ablation runner."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

from sklearn.feature_selection import SelectFromModel, SelectKBest, chi2, mutual_info_classif
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from ml_models.classifiers.logistic_regression import build_logistic_regression
from ml_models.features import build_feature_union
from ml_models.metrics import compute_classification_metrics
from ml_models.train_ml import TrainingConfig


def run_feature_selection_study(
    X_train: Sequence[str],
    y_train: Sequence[int],
    X_val: Sequence[str],
    y_val: Sequence[int],
    k_values: Sequence[int | str] = (20, 50, "all"),
    method: str = "chi2",
    config: TrainingConfig | None = None,
    output_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Evaluate feature count ablations inside a leakage-free pipeline."""
    cfg = config or TrainingConfig()
    score_fn = chi2 if method == "chi2" else mutual_info_classif

    # Determine actual fitted feature dimension on training split for safe k clamping
    probe_union = build_feature_union(max_features=cfg.max_features, ngram_range=cfg.ngram_range, min_df=cfg.min_df)
    max_dim = probe_union.fit_transform(list(X_train)).shape[1]

    results: list[dict[str, Any]] = []
    for k in k_values:
        effective_k: int | str = "all" if k == "all" else min(int(k), max_dim)
        pipe = Pipeline(
            steps=[
                (
                    "features",
                    build_feature_union(
                        max_features=cfg.max_features,
                        ngram_range=cfg.ngram_range,
                        min_df=cfg.min_df,
                    ),
                ),
                ("select", SelectKBest(score_func=score_fn, k=effective_k)),
                ("classifier", build_logistic_regression(random_state=cfg.random_state)),
            ]
        )
        pipe.fit(list(X_train), list(y_train))
        probs = pipe.predict_proba(list(X_val))[:, 1]
        metrics = compute_classification_metrics(y_val, probs, threshold=cfg.threshold)
        results.append(
            {
                "method": method,
                "k_requested": str(k),
                "k_effective": max_dim if effective_k == "all" else int(effective_k),
                "metrics": metrics,
            }
        )

    # Also include L1/embedded SelectFromModel comparison
    sfm_pipe = Pipeline(
        steps=[
            (
                "features",
                build_feature_union(
                    max_features=cfg.max_features,
                    ngram_range=cfg.ngram_range,
                    min_df=cfg.min_df,
                ),
            ),
            (
                "select",
                SelectFromModel(
                    LogisticRegression(
                        alpha=1.0,
                        l1_ratio=1.0,
                        solver="saga",
                        max_iter=1000,
                        random_state=cfg.random_state,
                    )
                ),
            ),
            ("classifier", build_logistic_regression(random_state=cfg.random_state)),
        ]
    )
    sfm_pipe.fit(list(X_train), list(y_train))
    sfm_probs = sfm_pipe.predict_proba(list(X_val))[:, 1]
    selected_count = int(sfm_pipe.named_steps["select"].get_support().sum())
    results.append(
        {
            "method": "select_from_model_l1",
            "k_requested": "auto",
            "k_effective": selected_count,
            "metrics": compute_classification_metrics(y_val, sfm_probs, threshold=cfg.threshold),
        }
    )

    if output_path is not None:
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(results, indent=2), encoding="utf-8")

    return results
