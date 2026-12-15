"""Scikit-learn feature transformers unifying TF-IDF and Module 3 NLP numeric features."""

from __future__ import annotations

from typing import Iterable

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import MinMaxScaler

from preprocessing.lemmatizer import lemmatize_batch
from preprocessing.pipeline import NUMERIC_FEATURE_NAMES, extract_numeric_vector


class TextLemmatizeTransformer(BaseEstimator, TransformerMixin):
    """Transform raw job posting text into canonical lemmatized text."""

    def fit(self, X: Iterable[str | None], y: object = None) -> "TextLemmatizeTransformer":
        return self

    def transform(self, X: Iterable[str | None]) -> list[str]:
        return lemmatize_batch(X)

    def get_feature_names_out(self, input_features: object = None) -> np.ndarray:
        if input_features is not None:
            return np.asarray(input_features, dtype=object)
        return np.asarray(["text"], dtype=object)


class NLPNumericTransformer(BaseEstimator, TransformerMixin):
    """Extract ordered Module 3 numeric NLP signals as a 2D float matrix."""

    def fit(self, X: Iterable[str | None], y: object = None) -> "NLPNumericTransformer":
        return self

    def transform(self, X: Iterable[str | None]) -> np.ndarray:
        rows = [extract_numeric_vector(text) for text in X]
        if not rows:
            return np.empty((0, len(NUMERIC_FEATURE_NAMES)), dtype=float)
        return np.asarray(rows, dtype=float)

    def get_feature_names_out(self, input_features: object = None) -> np.ndarray:
        return np.asarray(NUMERIC_FEATURE_NAMES, dtype=object)


def build_feature_union(
    max_features: int = 5000,
    ngram_range: tuple[int, int] = (1, 2),
    min_df: int = 1,
) -> FeatureUnion:
    """Build unified sparse/dense FeatureUnion over TF-IDF and scaled NLP numeric cues."""
    tfidf_branch = Pipeline(
        steps=[
            ("lemmatize", TextLemmatizeTransformer()),
            (
                "tfidf",
                TfidfVectorizer(
                    max_features=max_features,
                    ngram_range=ngram_range,
                    min_df=min_df,
                    sublinear_tf=True,
                    lowercase=False,
                ),
            ),
        ]
    )
    nlp_branch = Pipeline(
        steps=[
            ("extract_nlp", NLPNumericTransformer()),
            ("scale", MinMaxScaler(clip=True)),
        ]
    )
    return FeatureUnion(
        transformer_list=[
            ("tfidf_features", tfidf_branch),
            ("nlp_numeric", nlp_branch),
        ]
    )
