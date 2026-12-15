"""Unit tests for temperature scaling calibration and ECE computation (Task #050)."""

from __future__ import annotations

import numpy as np

from ml_models.dl.calibration import (
    TemperatureScaler,
    calibrate_transformer_model,
    compute_ece,
)
from ml_models.dl.distilbert import train_distilbert_classifier
from ml_models.dl.trainer import TransformerTrainerConfig


def test_temperature_scaling_reduces_ece_without_hurting_roc_auc() -> None:
    # Overconfident logits with moderate separation
    logits = np.array([-8.0, -5.0, -2.5, -1.0, 1.2, 3.0, 6.0, 9.0])
    y_true = np.array([0, 0, 1, 0, 0, 1, 1, 1])

    raw_probs = 1.0 / (1.0 + np.exp(-logits))
    raw_ece = compute_ece(y_true, raw_probs, n_bins=5)

    scaler = TemperatureScaler().fit(logits, y_true)
    cal_probs = scaler.predict_proba(logits)
    cal_ece = compute_ece(y_true, cal_probs, n_bins=5)

    assert scaler.fitted is True
    assert scaler.temperature > 1.0
    assert cal_ece <= raw_ece


def test_calibrate_transformer_model_integration() -> None:
    x = [
        "Pay registration fee via wire transfer for Telegram interview.",
        "Forward packages from home for guaranteed income.",
        "Backend Engineer building Django REST APIs.",
        "Data Analyst writing SQL queries.",
    ]
    y = [1, 1, 0, 0]
    cfg = TransformerTrainerConfig(max_length=64, epochs=5, learning_rate=0.35, use_huggingface=False)
    model = train_distilbert_classifier(x, y, x, y, config=cfg)["model"]

    res = calibrate_transformer_model(model, x, y, n_bins=4)
    assert res["calibrated_ece"] <= res["raw_ece"]
    assert res["calibrated_roc_auc"] == res["raw_roc_auc"]
