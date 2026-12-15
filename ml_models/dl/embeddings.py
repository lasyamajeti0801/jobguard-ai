"""Dense contextual embedding extractor for semantic similarity and duplicate detection."""

from __future__ import annotations

from typing import Any, Sequence

import numpy as np

from ml_models.dl.dataset import (
    JobPostingTokenizedDataset,
    JobTextInput,
    TransformerDatasetConfig,
)
from ml_models.dl.trainer import BaseTransformerClassifier, _extract_hashed_sequence_matrix


def cosine_similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """Compute cosine similarity between two 1D embedding vectors."""
    norm_a = float(np.linalg.norm(vec_a))
    norm_b = float(np.linalg.norm(vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return float(np.dot(vec_a, vec_b) / (norm_a * norm_b))


class ContextualEmbeddingExtractor:
    """Extracts fixed-dimension L2-normalized contextual embeddings for job postings."""

    def __init__(
        self,
        model: BaseTransformerClassifier | None = None,
        embedding_dim: int = 64,
        vocab_buckets: int = 2048,
        max_length: int = 256,
        random_state: int = 42,
    ) -> None:
        if embedding_dim <= 0:
            raise ValueError("embedding_dim must be positive.")
        self.model = model
        self.embedding_dim = embedding_dim
        self.vocab_buckets = vocab_buckets
        self.max_length = max_length
        rng = np.random.default_rng(random_state)
        self._projection = rng.normal(
            0.0, 1.0 / np.sqrt(embedding_dim), size=(vocab_buckets, embedding_dim)
        ).astype(np.float32)

    def encode(self, items: Sequence[JobTextInput | dict[str, Any] | str]) -> np.ndarray:
        """Return (N, D) float32 array of L2-normalized dense embeddings."""
        if not items:
            dim = self.model.config.hidden_dim if self.model is not None else self.embedding_dim
            return np.zeros((0, dim), dtype=np.float32)

        if self.model is not None and self.model.backend != "unfitted":
            return self.model.predict_embeddings(items)

        cfg = TransformerDatasetConfig(max_length=self.max_length, use_huggingface=False)
        ds = JobPostingTokenizedDataset(items, config=cfg)
        batch = ds.to_numpy_batch()
        bow = _extract_hashed_sequence_matrix(
            batch["input_ids"], batch["attention_mask"], self.vocab_buckets
        )
        dense = bow @ self._projection
        norms = np.linalg.norm(dense, axis=1, keepdims=True)
        norms = np.where(norms > 0, norms, 1.0)
        return (dense / norms).astype(np.float32)

    def similarity_matrix(self, items: Sequence[JobTextInput | dict[str, Any] | str]) -> np.ndarray:
        """Return pairwise cosine similarity matrix (N, N)."""
        embs = self.encode(items)
        return np.clip(embs @ embs.T, -1.0, 1.0)

    def find_near_duplicates(
        self,
        items: Sequence[JobTextInput | dict[str, Any] | str],
        threshold: float = 0.85,
    ) -> list[tuple[int, int, float]]:
        """Identify item pairs whose embedding cosine similarity meets or exceeds threshold."""
        sim = self.similarity_matrix(items)
        pairs: list[tuple[int, int, float]] = []
        n = sim.shape[0]
        for i in range(n):
            for j in range(i + 1, n):
                score = float(sim[i, j])
                if score >= threshold:
                    pairs.append((i, j, round(score, 4)))
        return pairs
