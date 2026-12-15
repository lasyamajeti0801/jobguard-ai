"""Classification evaluation metrics for binary recruitment fraud detection."""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def compute_classification_metrics(
    y_true: Sequence[int] | np.ndarray,
    y_prob: Sequence[float] | np.ndarray,
    threshold: float = 0.5,
) -> dict[str, Any]:
    """Compute Accuracy, Precision, Recall, F1, ROC-AUC, PR-AUC, and Confusion Matrix."""
    yt = np.asarray(y_true, dtype=int)
    yp = np.asarray(y_prob, dtype=float)
    y_pred = (yp >= threshold).astype(int)

    unique_classes = np.unique(yt)
    if len(unique_classes) == 2:
        roc_auc = float(roc_auc_score(yt, yp))
        pr_auc = float(average_precision_score(yt, yp))
    else:
        roc_auc = 0.0
        pr_auc = 0.0

    tn, fp, fn, tp = confusion_matrix(yt, y_pred, labels=[0, 1]).ravel()
    return {
        "accuracy": round(float(accuracy_score(yt, y_pred)), 4),
        "precision": round(float(precision_score(yt, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(yt, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(yt, y_pred, zero_division=0)), 4),
        "roc_auc": round(roc_auc, 4),
        "pr_auc": round(pr_auc, 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }
