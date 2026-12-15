"""Unit tests for transfer learning schedules and differential LRs (Task #046)."""

from __future__ import annotations

import pytest

from ml_models.dl.distilbert import DistilBertFraudClassifier
from ml_models.dl.trainer import TransformerTrainerConfig
from ml_models.dl.transfer_learning import (
    TransferLearningConfig,
    build_unfreeze_schedule,
    compute_layer_learning_rates,
    train_with_transfer_learning,
)


def test_differential_learning_rates_and_gradual_unfreezing() -> None:
    cfg = TransferLearningConfig(
        head_lr=1e-3,
        backbone_base_lr=5e-5,
        layer_decay=0.8,
        num_encoder_layers=4,
        freeze_embeddings=True,
        gradual_unfreeze_epochs=2,
        layers_per_unfreeze_step=1,
    )
    lrs = compute_layer_learning_rates(cfg)
    assert lrs["classifier_head"] == 1e-3
    assert lrs["encoder.layer.3"] > lrs["encoder.layer.2"] > lrs["encoder.layer.0"]
    assert lrs["embeddings"] == 0.0

    schedule = build_unfreeze_schedule(total_epochs=4, config=cfg)
    assert schedule[0]["trainable_layers"] == ["classifier_head", "encoder.layer.3"]
    assert "encoder.layer.0" in schedule[0]["frozen_layers"]
    assert "encoder.layer.2" in schedule[1]["trainable_layers"]
    assert "encoder.layer.0" in schedule[2]["trainable_layers"]
    assert "embeddings" in schedule[-1]["frozen_layers"]


def test_transfer_learning_validation_and_training_integration() -> None:
    with pytest.raises(ValueError):
        TransferLearningConfig(layer_decay=1.5)

    x = [
        "Pay registration fee via wire transfer for Telegram interview.",
        "Forward packages from home for guaranteed income.",
        "Backend Engineer building Django REST APIs.",
        "Data Analyst writing SQL queries.",
    ]
    y = [1, 1, 0, 0]
    model = DistilBertFraudClassifier(
        TransformerTrainerConfig(max_length=64, epochs=3, learning_rate=0.35, use_huggingface=False)
    )
    out = train_with_transfer_learning(model, x, y, x, y)
    assert len(out["unfreeze_schedule"]) == 3
    assert "classifier_head" in out["layer_learning_rates"]
