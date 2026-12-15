"""Grid evaluation of hybrid ensemble component weights on held-out validation splits."""

from __future__ import annotations

import itertools
import json
from pathlib import Path
import sys
from typing import Any, Sequence

import numpy as np
from sklearn.metrics import brier_score_loss

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from ml_models.metrics import compute_classification_metrics  # noqa: E402

MODALITY_ORDER: tuple[str, ...] = (
    "nlp_heuristic",
    "ml_ensemble",
    "bert_contextual",
    "recruiter_risk",
    "url_phishing",
)


def run_weight_sensitivity_study(
    component_matrix: Sequence[dict[str, float]],
    y_val: Sequence[int],
    *,
    grid_levels: Sequence[float] = (0.1, 0.2, 0.3, 0.4),
    output_dir: str | Path | None = None,
    max_candidates: int = 120,
) -> dict[str, Any]:
    """Evaluate normalized hybrid weight combinations on held-out validation probabilities."""
    yt = np.asarray(y_val, dtype=int)
    if len(component_matrix) != len(yt) or len(yt) == 0:
        raise ValueError("component_matrix and y_val must be non-empty and equal length.")

    probs_mat = np.asarray(
        [[float(row.get(m, 0.0)) for m in MODALITY_ORDER] for row in component_matrix],
        dtype=float,
    )

    candidates: list[dict[str, float]] = [
        {"nlp_heuristic": 0.20, "ml_ensemble": 0.25, "bert_contextual": 0.20, "recruiter_risk": 0.15, "url_phishing": 0.20}
    ]
    seen_tuples: set[tuple[float, ...]] = {tuple(candidates[0][m] for m in MODALITY_ORDER)}

    for raw in itertools.product(grid_levels, repeat=len(MODALITY_ORDER)):
        total = sum(raw)
        if total <= 0:
            continue
        norm = tuple(round(v / total, 4) for v in raw)
        if norm in seen_tuples:
            continue
        seen_tuples.add(norm)
        candidates.append(dict(zip(MODALITY_ORDER, norm)))
        if len(candidates) >= max_candidates:
            break

    trials: list[dict[str, Any]] = []
    for weights in candidates:
        w_vec = np.asarray([weights[m] for m in MODALITY_ORDER], dtype=float)
        w_vec = w_vec / np.sum(w_vec)
        val_probs = np.clip(probs_mat @ w_vec, 0.0, 1.0)
        metrics = compute_classification_metrics(yt, val_probs)
        brier = round(float(brier_score_loss(yt, val_probs)), 4)
        trials.append(
            {
                "weights": {m: round(float(w), 4) for m, w in zip(MODALITY_ORDER, w_vec)},
                "pr_auc": metrics["pr_auc"],
                "roc_auc": metrics["roc_auc"],
                "f1": metrics["f1"],
                "brier_score": brier,
            }
        )

    trials.sort(key=lambda item: (-item["pr_auc"], -item["f1"], item["brier_score"]))
    best = trials[0]
    payload: dict[str, Any] = {
        "evaluated_combinations": len(trials),
        "best_weights": best["weights"],
        "best_metrics": best,
        "top_trials": trials[:10],
    }

    if output_dir is not None:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        json_path = out / "weight_sensitivity.json"
        md_path = out / "weight_sensitivity.md"
        json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

        md_lines = [
            "# Hybrid Weight Sensitivity Study",
            "",
            f"- Combinations evaluated: {len(trials)}",
            f"- Optimal weights: `{best['weights']}`",
            "",
            "| Rank | PR-AUC | ROC-AUC | F1 | Brier | Weights |",
            "| ---: | ---: | ---: | ---: | ---: | :--- |",
        ]
        for idx, t in enumerate(trials[:10], start=1):
            md_lines.append(
                f"| {idx} | {t['pr_auc']:.4f} | {t['roc_auc']:.4f} | {t['f1']:.4f} | {t['brier_score']:.4f} | `{t['weights']}` |"
            )
        md_lines.append("")
        md_path.write_text("\n".join(md_lines), encoding="utf-8")
        payload["artifacts"] = {"json": str(json_path), "markdown": str(md_path)}

    return payload
