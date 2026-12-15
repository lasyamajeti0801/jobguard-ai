"""BERT-Base fine-tuning pipeline sharing the unified transformer classifier interface."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

from ml_models.dl.dataset import JobTextInput
from ml_models.dl.trainer import BaseTransformerClassifier, TransformerTrainerConfig


class BertFraudClassifier(BaseTransformerClassifier):
    """BERT-Base (`bert-base-uncased`) sequence fraud classifier."""

    architecture = "bert-base-uncased"

    def __init__(self, config: TransformerTrainerConfig | None = None) -> None:
        cfg = config or TransformerTrainerConfig(model_name="bert-base-uncased", hidden_dim=96)
        super().__init__(config=cfg)


def train_bert_classifier(
    X_train: Sequence[JobTextInput | dict[str, Any] | str],
    y_train: Sequence[int],
    X_val: Sequence[JobTextInput | dict[str, Any] | str],
    y_val: Sequence[int],
    config: TransformerTrainerConfig | None = None,
    output_dir: str | Path | None = None,
) -> dict[str, Any]:
    """Fine-tune BERT-Base classifier and optionally persist checkpoint + metrics JSON."""
    cfg = config or TransformerTrainerConfig(
        model_name="bert-base-uncased",
        epochs=8,
        hidden_dim=96,
        learning_rate=0.35,
    )
    model = BertFraudClassifier(config=cfg)
    model.fit(X_train, y_train, X_val, y_val)
    metrics = model.evaluate(X_val, y_val)

    artifact_paths: dict[str, str] = {}
    if output_dir is not None:
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)
        ckpt_path = model.save(out / "bert_checkpoint.joblib")
        metrics_path = out / "bert_metrics.json"
        metrics_path.write_text(
            json.dumps(
                {
                    "architecture": model.architecture,
                    "backend": model.backend,
                    "config": cfg.to_dict(),
                    "metrics": metrics,
                    "epoch_history": model.epoch_history,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        artifact_paths = {
            "checkpoint": str(ckpt_path),
            "metrics": str(metrics_path),
        }

    return {
        "model": model,
        "metrics": metrics,
        "epoch_history": model.epoch_history,
        "backend": model.backend,
        "artifacts": artifact_paths,
    }
