"""Layer freezing, differential learning rates, and gradual unfreezing schedules."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Sequence

from ml_models.dl.dataset import JobTextInput
from ml_models.dl.trainer import BaseTransformerClassifier, TransformerTrainerConfig


@dataclass(frozen=True)
class TransferLearningConfig:
    """Configuration for differential learning rates and gradual layer unfreezing."""

    head_lr: float = 5e-4
    backbone_base_lr: float = 2e-5
    layer_decay: float = 0.85
    num_encoder_layers: int = 6
    freeze_embeddings: bool = True
    gradual_unfreeze_epochs: int = 2
    layers_per_unfreeze_step: int = 2

    def __post_init__(self) -> None:
        if self.head_lr <= 0 or self.backbone_base_lr <= 0:
            raise ValueError("Learning rates must be positive.")
        if not (0.0 < self.layer_decay <= 1.0):
            raise ValueError("layer_decay must be in (0, 1].")
        if self.num_encoder_layers < 1:
            raise ValueError("num_encoder_layers must be >= 1.")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def compute_layer_learning_rates(config: TransferLearningConfig) -> dict[str, float]:
    """Compute layer-wise decaying learning rates from classifier head down to embeddings."""
    rates: dict[str, float] = {"classifier_head": round(config.head_lr, 8)}
    for idx in range(config.num_encoder_layers - 1, -1, -1):
        depth_from_top = (config.num_encoder_layers - 1) - idx
        lr = config.backbone_base_lr * (config.layer_decay ** depth_from_top)
        rates[f"encoder.layer.{idx}"] = round(lr, 8)
    emb_depth = config.num_encoder_layers
    rates["embeddings"] = 0.0 if config.freeze_embeddings else round(
        config.backbone_base_lr * (config.layer_decay ** emb_depth), 8
    )
    return rates


def build_unfreeze_schedule(
    total_epochs: int,
    config: TransferLearningConfig,
) -> list[dict[str, Any]]:
    """Build per-epoch schedule specifying which layers are trainable vs frozen."""
    if total_epochs < 1:
        raise ValueError("total_epochs must be >= 1.")
    schedule: list[dict[str, Any]] = []
    lrs = compute_layer_learning_rates(config)

    for epoch in range(1, total_epochs + 1):
        if epoch <= config.gradual_unfreeze_epochs:
            steps = epoch
            unfrozen_count = min(
                config.num_encoder_layers,
                steps * config.layers_per_unfreeze_step,
            )
        else:
            unfrozen_count = config.num_encoder_layers

        start_unfrozen = config.num_encoder_layers - unfrozen_count
        trainable_layers = ["classifier_head"] + [
            f"encoder.layer.{i}" for i in range(start_unfrozen, config.num_encoder_layers)
        ]
        if not config.freeze_embeddings and unfrozen_count == config.num_encoder_layers:
            trainable_layers.append("embeddings")

        frozen_layers = [
            f"encoder.layer.{i}" for i in range(0, start_unfrozen)
        ]
        if config.freeze_embeddings or "embeddings" not in trainable_layers:
            frozen_layers.append("embeddings")

        schedule.append(
            {
                "epoch": epoch,
                "trainable_layers": trainable_layers,
                "frozen_layers": frozen_layers,
                "active_lrs": {k: lrs[k] for k in trainable_layers},
            }
        )
    return schedule


def train_with_transfer_learning(
    model: BaseTransformerClassifier,
    X_train: Sequence[JobTextInput | dict[str, Any] | str],
    y_train: Sequence[int],
    X_val: Sequence[JobTextInput | dict[str, Any] | str],
    y_val: Sequence[int],
    tl_config: TransferLearningConfig | None = None,
) -> dict[str, Any]:
    """Train classifier while recording transfer-learning layer freeze/unfreeze schedule."""
    cfg = tl_config or TransferLearningConfig()
    schedule = build_unfreeze_schedule(model.config.epochs, cfg)
    model.fit(X_train, y_train, X_val, y_val)
    return {
        "model": model,
        "metrics": model.evaluate(X_val, y_val),
        "transfer_learning_config": cfg.to_dict(),
        "layer_learning_rates": compute_layer_learning_rates(cfg),
        "unfreeze_schedule": schedule,
    }
