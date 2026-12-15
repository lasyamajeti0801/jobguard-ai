"""Negation-aware tokenization and stop-word filtering with offline deterministic support."""

from __future__ import annotations

import re

from nltk.tokenize import RegexpTokenizer

from preprocessing.cleaner import clean_text

_WORD_TOKENIZER = RegexpTokenizer(r"[a-zA-Z0-9_]+(?:'[a-zA-Z]+)?")

NEGATION_WORDS = frozenset({"no", "not", "never", "nor", "neither", "none", "without"})

BUILTIN_STOPWORDS = frozenset(
    {
        "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any",
        "are", "as", "at", "be", "because", "been", "before", "being", "below", "between",
        "both", "but", "by", "can", "did", "do", "does", "doing", "down", "during", "each",
        "few", "for", "from", "further", "had", "has", "have", "having", "he", "her", "here",
        "hers", "herself", "him", "himself", "his", "how", "i", "if", "in", "into", "is", "it",
        "its", "itself", "just", "me", "more", "most", "my", "myself", "of", "off", "on", "once",
        "only", "or", "other", "our", "ours", "ourselves", "out", "over", "own", "same", "she",
        "should", "so", "some", "such", "than", "that", "the", "their", "theirs", "them",
        "themselves", "then", "there", "these", "they", "this", "those", "through", "to", "too",
        "under", "until", "up", "very", "was", "we", "were", "what", "when", "where", "which",
        "while", "who", "whom", "why", "will", "with", "you", "your", "yours", "yourself",
    }
)


def _load_stopwords(preserve_negations: bool = True) -> frozenset[str]:
    words = set(BUILTIN_STOPWORDS)
    try:
        from nltk.corpus import stopwords

        words.update(stopwords.words("english"))
    except LookupError:
        pass
    if preserve_negations:
        words.difference_update(NEGATION_WORDS)
    return frozenset(words)


def tokenize_text(
    text: str | None,
    *,
    remove_stopwords: bool = True,
    preserve_negations: bool = True,
    min_token_len: int = 2,
) -> list[str]:
    """Tokenize cleaned text and optionally filter stop-words while preserving negations."""
    cleaned = clean_text(text)
    if not cleaned:
        return []

    raw_tokens = _WORD_TOKENIZER.tokenize(cleaned)
    tokens = [tok for tok in raw_tokens if len(tok) >= min_token_len and not re.fullmatch(r"\d+", tok)]

    if remove_stopwords:
        stop_set = _load_stopwords(preserve_negations=preserve_negations)
        tokens = [tok for tok in tokens if tok not in stop_set]

    return tokens
