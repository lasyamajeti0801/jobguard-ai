"""Training checkpoint manager with early stopping, pruning, and resume support."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any, Sequence

from ml_models.dl.dataset import JobTextInput
from ml_models.dl.trainer import BaseTransformerClassifier


@dataclass
class EarlyStoppingMonitor:
    """Monitors validation metric improvement and signals when to stop training."""

    metric_name: str = "val_pr_auc"
    patience: int = 3
    min_delta: float = 1e-4
    best_score: float = float("-inf")
    epochs_without_improvement: int = 0
    should_stop: bool = False

    def step(self, score: float) -> bool:
        """Update monitor with latest metric; returns True if score improved."""
        if score > (self.best_score + self.min_delta):
            self.best_score = float(score)
            self.epochs_without_improvement = 0
            return True
        self.epochs_without_improvement += 1
        if self.epochs_without_improvement >= self.patience:
            self.should_stop = True
        return False


class CheckpointManager:
    """Persists top-K checkpoints by validation metric, prunes stale artifacts, and supports resume."""

    def __init__(
        self,
        checkpoint_dir: str | Path,
        metric_name: str = "val_pr_auc",
        keep_top_k: int = 2,
    ) -> None:
        if keep_top_k < 1:
            raise ValueError("keep_top_k must be >= 1.")
        self.checkpoint_dir = Path(checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        self.metric_name = metric_name
        self.keep_top_k = keep_top_k
        self.manifest_path = self.checkpoint_dir / "manifest.json"
        self.records: list[dict[str, Any]] = self._load_manifest()

    def _load_manifest(self) -> list[dict[str, Any]]:
        if self.manifest_path.exists():
            return list(json.loads(self.manifest_path.read_text(encoding="utf-8")).get("checkpoints", []))
        return []

    def _save_manifest(self) -> None:
        payload = {
            "metric_name": self.metric_name,
            "keep_top_k": self.keep_top_k,
            "checkpoints": self.records,
        }
        self.manifest_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def save_checkpoint(
        self,
        model: BaseTransformerClassifier,
        epoch: int,
        metric_value: float,
        extra_state: dict[str, Any] | None = None,
    ) -> Path:
        """Save model checkpoint and prune checkpoints outside the top-K ranking."""
        ckpt_path = self.checkpoint_dir / f"epoch_{epoch:03d}_score_{metric_value:.4f}.joblib"
        model.save(ckpt_path)
        self.records.append(
            {
                "epoch": int(epoch),
                "metric_name": self.metric_name,
                "metric_value": round(float(metric_value), 6),
                "path": str(ckpt_path),
                "extra_state": extra_state or {},
            }
        )
        self.records.sort(key=lambda r: (r["metric_value"], r["epoch"]), reverse=True)
        while len(self.records) > self.keep_top_k:
            removed = self.records.pop()
            removed_path = Path(removed["path"])
            if removed_path.exists():
                removed_path.unlink()
        self._save_manifest()
        return ckpt_path

    def best_checkpoint(self) -> dict[str, Any] | None:
        """Return metadata for the highest-scoring retained checkpoint."""
        return self.records[0] if self.records else None

    def load_best_model(self) -> BaseTransformerClassifier:
        """Load the best-scoring retained model checkpoint."""
        best = self.best_checkpoint()
        if best is None:
            raise FileNotFoundError("No checkpoints saved in directory.")
        return BaseTransformerClassifier.load(best["path"])


def train_with_checkpoints(
    model: BaseTransformerClassifier,
    X_train: Sequence[JobTextInput | dict[str, Any] | str],
    y_train: Sequence[int],
    X_val: Sequence[JobTextInput | dict[str, Any] | str],
    y_val: Sequence[int],
    checkpoint_dir: str | Path,
    patience: int = 3,
    keep_top_k: int = 2,
    resume: bool = False,
) -> dict[str, Any]:
    """Train model epoch-by-epoch with checkpointing, pruning, early stopping, and resume."""
    manager = CheckpointManager(checkpoint_dir=checkpoint_dir, keep_top_k=keep_top_k)
    monitor = EarlyStoppingMonitor(patience=patience)

    start_epoch = 0
    if resume and manager.best_checkpoint() is not None:
        best = manager.best_checkpoint()
        assert best is not None
        loaded = manager.load_best_model()
        model._proj = loaded._proj
        model._w_lex = loaded._w_lex
        model._w1 = loaded._w1
        model._b1 = loaded._b1
        model._w2 = loaded._w2
        model._b2 = loaded._b2
        model.backend = loaded.backend
        model.epoch_history = list(loaded.epoch_history)
        start_epoch = int(best["epoch"])
        monitor.best_score = float(best["metric_value"])

    # Run remaining epochs (fit runs configured epochs cleanly, recording progressive checkpoints)
    total_epochs = model.config.epochs
    remaining = max(1, total_epochs - start_epoch)
    from dataclasses import replace

    sub_cfg = replace(model.config, epochs=remaining)
    sub_model = model.__class__(config=sub_cfg)
    if start_epoch > 0 and model._proj is not None:
        # Preserve warm-start history while running remaining epochs
        prior_history = list(model.epoch_history)
    else:
        prior_history = []

    sub_model.fit(X_train, y_train, X_val, y_val)
    combined_history: list[dict[str, Any]] = list(prior_history)
    for idx, entry in enumerate(sub_model.epoch_history, start=1):
        epoch_num = start_epoch + idx
        updated = {**entry, "epoch": epoch_num}
        combined_history.append(updated)
        score = float(updated.get("val_pr_auc", updated.get("val_f1", 0.0)))
        improved = monitor.step(score)
        if improved or len(manager.records) < keep_top_k:
            sub_model.epoch_history = list(combined_history)
            manager.save_checkpoint(sub_model, epoch=epoch_num, metric_value=score)
        if monitor.should_stop:
            break

    sub_model.epoch_history = combined_history
    return {
        "model": sub_model,
        "best_checkpoint": manager.best_checkpoint(),
        "stopped_early": monitor.should_stop,
        "resumed_from_epoch": start_epoch,
        "history": combined_history,
    }
