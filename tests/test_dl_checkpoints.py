"""Unit tests for checkpoint manager, early stopping, pruning, and resume (Task #047)."""

from __future__ import annotations

from pathlib import Path

from ml_models.dl.checkpoints import (
    CheckpointManager,
    EarlyStoppingMonitor,
    train_with_checkpoints,
)
from ml_models.dl.distilbert import DistilBertFraudClassifier
from ml_models.dl.trainer import TransformerTrainerConfig


def test_checkpoint_pruning_and_early_stopping(tmp_path: Path) -> None:
    monitor = EarlyStoppingMonitor(patience=2, min_delta=0.01)
    assert monitor.step(0.70) is True
    assert monitor.step(0.705) is False
    assert monitor.should_stop is False
    assert monitor.step(0.705) is False
    assert monitor.should_stop is True

    x = [
        "Pay registration fee via wire transfer for Telegram interview.",
        "Forward packages from home for guaranteed weekly income.",
        "Senior Backend Engineer building Django REST APIs.",
        "Data Analyst writing SQL and Python ETL pipelines.",
    ]
    y = [1, 1, 0, 0]
    model = DistilBertFraudClassifier(
        TransformerTrainerConfig(max_length=64, epochs=2, learning_rate=0.35, use_huggingface=False)
    )
    model.fit(x, y, x, y)

    mgr = CheckpointManager(tmp_path / "ckpts", keep_top_k=2)
    mgr.save_checkpoint(model, epoch=1, metric_value=0.72)
    mgr.save_checkpoint(model, epoch=2, metric_value=0.85)
    mgr.save_checkpoint(model, epoch=3, metric_value=0.81)

    assert len(mgr.records) == 2
    assert mgr.best_checkpoint()["epoch"] == 2
    files = list((tmp_path / "ckpts").glob("*.joblib"))
    assert len(files) == 2


def test_resume_interrupted_training_from_checkpoint(tmp_path: Path) -> None:
    x = [
        "Pay registration fee via wire transfer for Telegram interview.",
        "Forward packages from home for guaranteed weekly income.",
        "Senior Backend Engineer building Django REST APIs.",
        "Data Analyst writing SQL and Python ETL pipelines.",
    ]
    y = [1, 1, 0, 0]
    ckpt_dir = tmp_path / "resume_ckpts"

    initial = DistilBertFraudClassifier(
        TransformerTrainerConfig(max_length=64, epochs=2, learning_rate=0.35, use_huggingface=False)
    )
    first_run = train_with_checkpoints(
        initial, x, y, x, y, checkpoint_dir=ckpt_dir, patience=5, keep_top_k=2, resume=False
    )
    assert first_run["resumed_from_epoch"] == 0
    assert len(first_run["history"]) == 2

    resumed_model = DistilBertFraudClassifier(
        TransformerTrainerConfig(max_length=64, epochs=4, learning_rate=0.35, use_huggingface=False)
    )
    second_run = train_with_checkpoints(
        resumed_model, x, y, x, y, checkpoint_dir=ckpt_dir, patience=5, keep_top_k=2, resume=True
    )
    assert second_run["resumed_from_epoch"] >= 1
    assert len(second_run["history"]) > len(first_run["history"])
