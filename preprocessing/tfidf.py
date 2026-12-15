"""Leakage-free TF-IDF feature extractor and joblib persistence wrapper."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import joblib
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer

from preprocessing.lemmatizer import lemmatize_batch


class TfidfFeatureExtractor:
    """N-gram TF-IDF extractor fit exclusively on training texts and persisted via joblib."""

    def __init__(
        self,
        max_features: int = 10000,
        ngram_range: tuple[int, int] = (1, 2),
        min_df: int = 1,
        sublinear_tf: bool = True,
    ) -> None:
        self.max_features = max_features
        self.ngram_range = ngram_range
        self.min_df = min_df
        self.sublinear_tf = sublinear_tf
        self.vectorizer = TfidfVectorizer(
            max_features=max_features,
            ngram_range=ngram_range,
            min_df=min_df,
            sublinear_tf=sublinear_tf,
            lowercase=False,
        )
        self._is_fitted = False

    def fit(self, train_texts: Iterable[str | None]) -> "TfidfFeatureExtractor":
        """Fit TF-IDF vocabulary strictly on training split texts."""
        lemmas = lemmatize_batch(train_texts)
        self.vectorizer.fit(lemmas)
        self._is_fitted = True
        return self

    def transform(self, texts: Iterable[str | None]) -> csr_matrix:
        """Transform texts using already-fitted vocabulary without mutating state."""
        if not self._is_fitted:
            raise RuntimeError("TfidfFeatureExtractor must be fitted before calling transform().")
        lemmas = lemmatize_batch(texts)
        return self.vectorizer.transform(lemmas)

    def fit_transform(self, train_texts: Iterable[str | None]) -> csr_matrix:
        """Fit on training split texts and return transformed sparse matrix."""
        self.fit(train_texts)
        return self.transform(train_texts)

    def feature_names(self) -> list[str]:
        """Return ordered vocabulary feature names."""
        if not self._is_fitted:
            return []
        return list(self.vectorizer.get_feature_names_out())

    def save(self, path: str | Path) -> Path:
        """Persist fitted extractor via joblib."""
        if not self._is_fitted:
            raise RuntimeError("Cannot save an unfitted TfidfFeatureExtractor.")
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, target)
        return target

    @classmethod
    def load(cls, path: str | Path) -> "TfidfFeatureExtractor":
        """Load persisted extractor from joblib file."""
        return joblib.load(Path(path))
