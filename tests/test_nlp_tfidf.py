"""Unit tests for TF-IDF feature extraction, leakage safety, and persistence."""

from pathlib import Path

import numpy as np
import pytest

from preprocessing.tfidf import TfidfFeatureExtractor


def test_tfidf_fit_transform_zero_leakage_and_roundtrip(tmp_path: Path) -> None:
    train = [
        "Pay registration fee via wire transfer for immediate remote job.",
        "Build Python Django REST APIs with PostgreSQL database migrations.",
    ]
    val = [
        "Exclusive unseen_validation_only_token offer with registration fee.",
    ]

    extractor = TfidfFeatureExtractor(max_features=500, ngram_range=(1, 2), min_df=1)
    with pytest.raises(RuntimeError):
        extractor.transform(val)

    x_train = extractor.fit_transform(train)
    vocab_before = set(extractor.feature_names())
    x_val = extractor.transform(val)
    vocab_after = set(extractor.feature_names())

    assert vocab_before == vocab_after
    assert "unseen_validation_only_token" not in vocab_after
    assert x_train.shape[0] == 2
    assert x_val.shape == (1, x_train.shape[1])

    artifact = extractor.save(tmp_path / "tfidf.joblib")
    reloaded = TfidfFeatureExtractor.load(artifact)
    x_val_reloaded = reloaded.transform(val)
    assert np.allclose(x_val.toarray(), x_val_reloaded.toarray())
