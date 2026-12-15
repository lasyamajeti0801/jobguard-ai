"""Post-hoc temperature scaling calibration and Expected Calibration Error (ECE) metrics."""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np
from scipy.optimize import minimize_scalar
from sklearn.metrics import roc_auc_score

from ml_models.dl.dataset import JobTextInput
from ml_models.dl.trainer import BaseTransformerClassifier


def _sigmoid(x: np.ndarray) -> np.ndarray:
    clipped = np.clip(x, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-clipped))


def compute_ece(
    y_true: Sequence[int] | np.ndarray,
    y_prob: Sequence[float] | np.ndarray,
    n_bins: int = 10,
) -> float:
    """Compute Expected Calibration Error (ECE) across uniform probability bins."""
    if n_bins < 1:
        raise ValueError("n_bins must be >= 1.")
    yt = np.asarray(y_true, dtype=float)
    yp = np.clip(np.asarray(y_prob, dtype=float), 0.0, 1.0)
    if len(yt) == 0:
        return 0.0

    bin_edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = float(len(yt))
    for idx in range(n_bins):
        low, high = bin_edges[idx], bin_edges[idx + 1]
        if idx == n_bins - 1:
            mask = (yp >= low) & (yp <= high)
        else:
            mask = (yp >= low) & (yp < high)
        if not np.any(mask):
            continue
        acc = float(np.mean(yt[mask]))
        conf = float(np.mean(yp[mask]))
        ece += (float(np.sum(mask)) / n) * abs(acc - conf)
    return round(float(ece), 6)


class TemperatureScaler:
    """Fits scalar temperature T > 0 on validation logits to minimize NLL."""

    def __init__(self, initial_temperature: float = 1.0) -> None:
        if initial_temperature <= 0:
            raise ValueError("initial_temperature must be > 0.")
        self.temperature: float = float(initial_temperature)
        self.fitted: bool = False

    def fit(self, logits: Sequence[float] | np.ndarray, y_true: Sequence[int] | np.ndarray) -> "TemperatureScaler":
        """Optimize scalar temperature on held-out validation logits."""
        z = np.asarray(logits, dtype=float)
        y = np.asarray(y_true, dtype=float)
        if len(z) != len(y) or len(z) == 0:
            raise ValueError("logits and y_true must be non-empty and equal length.")

        def nll(temp: float) -> float:
            probs = np.clip(_sigmoid(z / temp), 1e-7, 1.0 - 1e-7)
            return float(-np.mean(y * np.log(probs) + (1.0 - y) * np.log(1.0 - probs)))

        res = minimize_scalar(nll, bounds=(0.05, 10.0), method="bounded")
        self.temperature = float(res.x)
        self.fitted = True
        return self

    def predict_proba(self, logits: Sequence[float] | np.ndarray) -> np.ndarray:
        """Apply learned temperature scaling and return calibrated fraud probabilities."""
        z = np.asarray(logits, dtype=float)
        return np.clip(_sigmoid(z / self.temperature), 0.0, 1.0)


def calibrate_transformer_model(
    model: BaseTransformerClassifier,
    X_val: Sequence[JobTextInput | dict[str, Any] | str],
    y_val: Sequence[int],
    n_bins: int = 10,
) -> dict[str, Any]:
    """Fit TemperatureScaler on held-out validation logits and report ECE & ROC-AUC."""
    logits = model.predict_logits(X_val)
    raw_probs = _sigmoid(logits)
    scaler = TemperatureScaler().fit(logits, y_val)
    cal_probs = scaler.predict_proba(logits)

    yt = np.asarray(y_val, dtype=int)
    has_both = len(np.unique(yt)) == 2
    raw_auc = float(roc_auc_score(yt, raw_probs)) if has_both else 0.0
    cal_auc = float(roc_auc_score(yt, cal_probs)) if has_both else 0.0

    return {
        "scaler": scaler,
        "temperature": round(scaler.temperature, 4),
        "raw_ece": compute_ece(yt, raw_probs, n_bins=n_bins),
        "calibrated_ece": compute_ece(yt, cal_probs, n_bins=n_bins),
        "raw_roc_auc": round(raw_auc, 4),
        "calibrated_roc_auc": round(cal_auc, 4),
    }
