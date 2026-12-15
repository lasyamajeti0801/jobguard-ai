"""Unit tests for dense contextual embedding extractor (Task #045)."""

from __future__ import annotations

import numpy as np

from ml_models.dl.embeddings import ContextualEmbeddingExtractor, cosine_similarity


def test_embeddings_are_fixed_dim_normalized_and_capture_similarity() -> None:
    extractor = ContextualEmbeddingExtractor(embedding_dim=64, random_state=42)
    postings = [
        "Urgent remote data entry clerk pay $150 registration fee via wire transfer",
        "Urgent remote data entry clerk pay $150 registration fee via wire transfer today",
        "Senior Backend Software Engineer building PostgreSQL Django REST APIs",
    ]
    embs = extractor.encode(postings)
    assert embs.shape == (3, 64)
    norms = np.linalg.norm(embs, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-5)

    sim_dup = cosine_similarity(embs[0], embs[1])
    sim_diff = cosine_similarity(embs[0], embs[2])
    assert sim_dup > 0.85
    assert sim_dup > sim_diff

    dups = extractor.find_near_duplicates(postings, threshold=0.85)
    assert any(i == 0 and j == 1 for i, j, _ in dups)
