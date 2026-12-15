"""DistilBERT fine-tuning pipeline for recruitment fraud detection."""

from __future__ import annotations

from typing import Any, Sequence

from ml_models.dl.dataset import JobTextInput
from ml_models.dl.trainer import BaseTransformerClassifier, TransformerTrainerConfig


class DistilBertFraudClassifier(BaseTransformerClassifier):
    """DistilBERT (`distilbert-base-uncased`) sequence fraud classifier."""

    architecture = "distilbert-base-uncased"

    def __init__(self, config: TransformerTrainerConfig | None = None) -> None:
        cfg = config or TransformerTrainerConfig(model_name="distilbert-base-uncased")
        super().__init__(config=cfg)


def train_distilbert_classifier(
    X_train: Sequence[JobTextInput | dict[str, Any] | str],
    y_train: Sequence[int],
    X_val: Sequence[JobTextInput | dict[str, Any] | str],
    y_val: Sequence[int],
    config: TransformerTrainerConfig | None = None,
) -> dict[str, Any]:
    """Fine-tune DistilBERT classifier and return fitted model, history, and validation metrics."""
    cfg = config or TransformerTrainerConfig(model_name="distilbert-base-uncased", epochs=6)
    model = DistilBertFraudClassifier(config=cfg)
    model.fit(X_train, y_train, X_val, y_val)
    metrics = model.evaluate(X_val, y_val)
    return {
        "model": model,
        "metrics": metrics,
        "epoch_history": model.epoch_history,
        "backend": model.backend,
    }
