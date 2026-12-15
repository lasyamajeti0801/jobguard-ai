"""POS-aware lemmatization pipeline with spaCy/NLTK support and deterministic offline fallback."""

from __future__ import annotations

from functools import lru_cache
from typing import Iterable

from preprocessing.tokenizer import tokenize_text

IRREGULAR_LEMMAS = {
    "paid": "pay",
    "paying": "pay",
    "pays": "pay",
    "sent": "send",
    "sending": "send",
    "fees": "fee",
    "applying": "apply",
    "applied": "apply",
    "applies": "apply",
    "hiring": "hire",
    "hired": "hire",
    "hires": "hire",
    "running": "run",
    "ran": "run",
    "making": "make",
    "made": "make",
    "getting": "get",
    "got": "get",
    "earning": "earn",
    "earned": "earn",
    "earns": "earn",
    "requiring": "require",
    "required": "require",
    "requires": "require",
}


@lru_cache(maxsize=1)
def _get_wordnet_lemmatizer():
    try:
        from nltk.stem import WordNetLemmatizer

        lemmatizer = WordNetLemmatizer()
        lemmatizer.lemmatize("tests", pos="n")
        return lemmatizer
    except Exception:
        return None


def _rule_lemmatize(token: str) -> str:
    if token in IRREGULAR_LEMMAS:
        return IRREGULAR_LEMMAS[token]
    if len(token) > 5 and token.endswith("ies"):
        return token[:-3] + "y"
    if len(token) > 5 and token.endswith("ing"):
        stem = token[:-3]
        if len(stem) >= 3 and stem[-1] == stem[-2]:
            stem = stem[:-1]
        return stem
    if len(token) > 4 and token.endswith("ed"):
        stem = token[:-2]
        if len(stem) >= 3 and stem[-1] == stem[-2]:
            stem = stem[:-1]
        return stem
    if len(token) > 4 and token.endswith("s") and not token.endswith(("ss", "us", "is")):
        return token[:-1]
    return token


def lemmatize_tokens(tokens: Iterable[str]) -> list[str]:
    """Lemmatize a sequence of lowercase tokens deterministically."""
    wn = _get_wordnet_lemmatizer()
    out: list[str] = []
    for tok in tokens:
        if tok in IRREGULAR_LEMMAS:
            out.append(IRREGULAR_LEMMAS[tok])
            continue
        if wn is not None:
            lemma = wn.lemmatize(tok, pos="v")
            if lemma == tok:
                lemma = wn.lemmatize(tok, pos="n")
            out.append(lemma)
        else:
            out.append(_rule_lemmatize(tok))
    return out


def lemmatize_text(text: str | None) -> str:
    """Tokenize and lemmatize raw text into space-separated canonical lemmas."""
    tokens = tokenize_text(text)
    return " ".join(lemmatize_tokens(tokens))


def lemmatize_batch(texts: Iterable[str | None]) -> list[str]:
    """Batch-transform multiple job descriptions into lemmatized strings."""
    return [lemmatize_text(t) for t in texts]
