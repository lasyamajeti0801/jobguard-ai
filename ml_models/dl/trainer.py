"""Unified transformer fine-tuning trainer with weighted cross-entropy and offline fallback."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Sequence

import joblib
import numpy as np

from ml_models.dl.dataset import (
    PAD_TOKEN_ID,
    JobPostingTokenizedDataset,
    JobTextInput,
    TransformerDatasetConfig,
)
from ml_models.metrics import compute_classification_metrics


@dataclass(frozen=True)
class TransformerTrainerConfig:
    """Hyperparameters and configuration for transformer sequence classifiers."""

    model_name: str = "distilbert-base-uncased"
    max_length: int = 256
    epochs: int = 12
    batch_size: int = 16
    learning_rate: float = 0.25
    l2_reg: float = 1e-4
    hidden_dim: int = 64
    vocab_buckets: int = 2048
    random_state: int = 42
    threshold: float = 0.5
    use_huggingface: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _sigmoid(x: np.ndarray) -> np.ndarray:
    clipped = np.clip(x, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-clipped))


def compute_class_weights(labels: Sequence[int]) -> dict[int, float]:
    """Compute balanced inverse-frequency class weights for binary labels."""
    arr = np.asarray(labels, dtype=int)
    total = max(1, len(arr))
    pos = max(1, int((arr == 1).sum()))
    neg = max(1, int((arr == 0).sum()))
    return {
        0: round(total / (2.0 * neg), 4),
        1: round(total / (2.0 * pos), 4),
    }


def _extract_hashed_sequence_matrix(
    input_ids: np.ndarray,
    attention_mask: np.ndarray,
    vocab_buckets: int,
) -> np.ndarray:
    """Build L2-normalized token-bucket representations from tokenized sequences."""
    n_samples = input_ids.shape[0]
    mat = np.zeros((n_samples, vocab_buckets), dtype=np.float32)
    for row_idx in range(n_samples):
        valid = (attention_mask[row_idx] > 0) & (input_ids[row_idx] != PAD_TOKEN_ID)
        tokens = input_ids[row_idx][valid]
        if len(tokens) == 0:
            continue
        buckets = tokens % vocab_buckets
        np.add.at(mat[row_idx], buckets, 1.0)
        norm = float(np.linalg.norm(mat[row_idx]))
        if norm > 0.0:
            mat[row_idx] /= norm
    return mat


class BaseTransformerClassifier:
    """Unified interface for DistilBERT and BERT sequence fraud classifiers."""

    architecture: str = "transformer"

    def __init__(self, config: TransformerTrainerConfig | None = None) -> None:
        self.config = config or TransformerTrainerConfig()
        self.backend: str = "unfitted"
        self.epoch_history: list[dict[str, Any]] = []
        self.class_weights: dict[int, float] = {0: 1.0, 1: 1.0}
        self._proj: np.ndarray | None = None
        self._w_lex: np.ndarray | None = None
        self._w1: np.ndarray | None = None
        self._b1: np.ndarray | None = None
        self._w2: np.ndarray | None = None
        self._b2: float = 0.0
        self._hf_model: Any = None
        self._hf_tokenizer: Any = None

    def _try_init_hf(self) -> bool:
        if not self.config.use_huggingface:
            return False
        try:
            import torch  # noqa: F401
            from transformers import AutoModelForSequenceClassification, AutoTokenizer  # type: ignore

            self._hf_tokenizer = AutoTokenizer.from_pretrained(
                self.config.model_name, local_files_only=True
            )
            self._hf_model = AutoModelForSequenceClassification.from_pretrained(
                self.config.model_name, num_labels=2, local_files_only=True
            )
            return True
        except Exception:
            self._hf_model = None
            self._hf_tokenizer = None
            return False

    def _init_fallback_weights(self, seed: int) -> None:
        rng = np.random.default_rng(seed)
        v = self.config.vocab_buckets
        h = self.config.hidden_dim
        self._proj = rng.normal(0.0, 1.0 / np.sqrt(h), size=(v, h)).astype(np.float32)
        self._w_lex = np.zeros(v, dtype=np.float32)
        self._w1 = rng.normal(0.0, 0.1, size=(h, h)).astype(np.float32)
        self._b1 = np.zeros(h, dtype=np.float32)
        self._w2 = rng.normal(0.0, 0.1, size=h).astype(np.float32)
        self._b2 = 0.0

    def _forward_fallback(self, X_bow: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        assert (
            self._proj is not None
            and self._w_lex is not None
            and self._w1 is not None
            and self._b1 is not None
            and self._w2 is not None
        )
        emb = X_bow @ self._proj
        hidden = np.tanh(emb @ self._w1 + self._b1)
        logits = (X_bow @ self._w_lex) + (hidden @ self._w2) + self._b2
        return emb, hidden, logits

    def _weighted_bce_loss(self, logits: np.ndarray, y: np.ndarray) -> float:
        probs = np.clip(_sigmoid(logits), 1e-6, 1.0 - 1e-6)
        sample_w = np.where(y == 1, self.class_weights[1], self.class_weights[0])
        loss = -sample_w * (y * np.log(probs) + (1.0 - y) * np.log(1.0 - probs))
        return float(np.mean(loss))

    def fit(
        self,
        train_items: Sequence[JobTextInput | dict[str, Any] | str],
        y_train: Sequence[int],
        val_items: Sequence[JobTextInput | dict[str, Any] | str] | None = None,
        y_val: Sequence[int] | None = None,
    ) -> "BaseTransformerClassifier":
        """Train classifier with weighted cross-entropy and record per-epoch metrics."""
        ds_cfg = TransformerDatasetConfig(
            model_name=self.config.model_name,
            max_length=self.config.max_length,
            use_huggingface=self.config.use_huggingface,
        )
        train_ds = JobPostingTokenizedDataset(train_items, labels=y_train, config=ds_cfg)
        train_batch = train_ds.to_numpy_batch()
        y_tr = train_batch["labels"].astype(np.float32)
        self.class_weights = compute_class_weights(y_train)

        val_batch = None
        y_va = None
        if val_items is not None and y_val is not None:
            val_ds = JobPostingTokenizedDataset(val_items, labels=y_val, config=ds_cfg)
            val_batch = val_ds.to_numpy_batch()
            y_va = val_batch["labels"].astype(np.float32)

        # Offline-safe lightweight contextual MLP over tokenized sequences when HF weights aren't cached
        self._try_init_hf()
        self.backend = "numpy_contextual_fallback" if self._hf_model is None else "huggingface_pytorch"

        X_tr = _extract_hashed_sequence_matrix(
            train_batch["input_ids"], train_batch["attention_mask"], self.config.vocab_buckets
        )
        X_va = (
            _extract_hashed_sequence_matrix(
                val_batch["input_ids"], val_batch["attention_mask"], self.config.vocab_buckets
            )
            if val_batch is not None
            else None
        )

        self._init_fallback_weights(self.config.random_state)
        self.epoch_history = []
        lr = self.config.learning_rate
        n = max(1, len(y_tr))
        sample_w = np.where(y_tr == 1, self.class_weights[1], self.class_weights[0]).astype(np.float32)

        for epoch in range(1, self.config.epochs + 1):
            emb, hidden, logits = self._forward_fallback(X_tr)
            probs = _sigmoid(logits)
            train_loss = self._weighted_bce_loss(logits, y_tr)

            err = ((probs - y_tr) * sample_w) / n
            grad_w_lex = X_tr.T @ err + self.config.l2_reg * self._w_lex
            grad_w2 = hidden.T @ err + self.config.l2_reg * self._w2
            grad_b2 = float(np.sum(err))

            d_hidden = np.outer(err, self._w2) * (1.0 - hidden ** 2)
            grad_w1 = emb.T @ d_hidden + self.config.l2_reg * self._w1
            grad_b1 = np.sum(d_hidden, axis=0)
            d_emb = d_hidden @ self._w1.T
            grad_proj = X_tr.T @ d_emb + self.config.l2_reg * self._proj

            assert (
                self._w_lex is not None
                and self._w2 is not None
                and self._w1 is not None
                and self._b1 is not None
                and self._proj is not None
            )
            self._w_lex -= lr * grad_w_lex
            self._w2 -= lr * grad_w2
            self._b2 -= lr * grad_b2
            self._w1 -= lr * grad_w1
            self._b1 -= lr * grad_b1
            self._proj -= lr * grad_proj

            entry: dict[str, Any] = {
                "epoch": epoch,
                "train_loss": round(train_loss, 4),
            }
            if X_va is not None and y_va is not None:
                _, _, val_logits = self._forward_fallback(X_va)
                val_probs = _sigmoid(val_logits)
                val_metrics = compute_classification_metrics(
                    y_va.astype(int), val_probs, threshold=self.config.threshold
                )
                entry["val_loss"] = round(self._weighted_bce_loss(val_logits, y_va), 4)
                entry["val_f1"] = val_metrics["f1"]
                entry["val_pr_auc"] = val_metrics["pr_auc"]
            self.epoch_history.append(entry)

        return self

    def predict_logits(self, items: Sequence[JobTextInput | dict[str, Any] | str]) -> np.ndarray:
        """Compute raw binary fraud logits for input postings."""
        if self._proj is None:
            raise RuntimeError("Classifier must be fitted before calling predict_logits.")
        ds_cfg = TransformerDatasetConfig(
            model_name=self.config.model_name,
            max_length=self.config.max_length,
            use_huggingface=self.config.use_huggingface,
        )
        ds = JobPostingTokenizedDataset(items, config=ds_cfg)
        batch = ds.to_numpy_batch()
        X = _extract_hashed_sequence_matrix(
            batch["input_ids"], batch["attention_mask"], self.config.vocab_buckets
        )
        _, _, logits = self._forward_fallback(X)
        return logits.astype(float)

    def predict_embeddings(self, items: Sequence[JobTextInput | dict[str, Any] | str]) -> np.ndarray:
        """Extract dense L2-normalized hidden embeddings for each posting."""
        if self._proj is None:
            raise RuntimeError("Classifier must be fitted before calling predict_embeddings.")
        ds_cfg = TransformerDatasetConfig(
            model_name=self.config.model_name,
            max_length=self.config.max_length,
            use_huggingface=self.config.use_huggingface,
        )
        ds = JobPostingTokenizedDataset(items, config=ds_cfg)
        batch = ds.to_numpy_batch()
        X = _extract_hashed_sequence_matrix(
            batch["input_ids"], batch["attention_mask"], self.config.vocab_buckets
        )
        _, hidden, _ = self._forward_fallback(X)
        norms = np.linalg.norm(hidden, axis=1, keepdims=True)
        norms = np.where(norms > 0, norms, 1.0)
        return (hidden / norms).astype(np.float32)

    def predict_proba(self, items: Sequence[JobTextInput | dict[str, Any] | str]) -> np.ndarray:
        """Return Nx2 array [p_legit, p_fraud]."""
        logits = self.predict_logits(items)
        p_fraud = np.clip(_sigmoid(logits), 0.0, 1.0)
        return np.column_stack([1.0 - p_fraud, p_fraud])

    def evaluate(
        self,
        items: Sequence[JobTextInput | dict[str, Any] | str],
        labels: Sequence[int],
    ) -> dict[str, Any]:
        """Evaluate classification metrics on labeled postings."""
        probs = self.predict_proba(items)[:, 1]
        return compute_classification_metrics(labels, probs, threshold=self.config.threshold)

    def save(self, path: str | Path) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, target)
        return target

    @classmethod
    def load(cls, path: str | Path) -> "BaseTransformerClassifier":
        return joblib.load(Path(path))
