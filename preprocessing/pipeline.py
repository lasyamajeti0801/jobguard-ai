"""Unified NLP feature extraction pipeline combining all Module 3 components."""

from __future__ import annotations

from typing import Any

from preprocessing.cleaner import clean_text
from preprocessing.lemmatizer import lemmatize_tokens
from preprocessing.manipulation import detect_manipulative_language
from preprocessing.ner import extract_entities
from preprocessing.phrases import match_suspicious_phrases
from preprocessing.sentiment import analyze_sentiment
from preprocessing.tokenizer import tokenize_text
from preprocessing.urgency import detect_urgency

NUMERIC_FEATURE_NAMES: tuple[str, ...] = (
    "char_len",
    "token_count",
    "lemma_count",
    "org_count",
    "money_count",
    "gpe_count",
    "person_count",
    "missing_org",
    "polarity",
    "subjectivity",
    "hype_index",
    "urgency_score",
    "manipulation_score",
    "phrase_risk_score",
)


def extract_nlp_features(text: str | None) -> dict[str, Any]:
    """Run all Module 3 NLP extractors and return structured diagnostics + numeric vector."""
    raw = text or ""
    cleaned = clean_text(raw)
    tokens = tokenize_text(raw)
    lemmas = lemmatize_tokens(tokens)
    ner = extract_entities(raw)
    sentiment = analyze_sentiment(raw)
    urgency = detect_urgency(raw)
    manipulation = detect_manipulative_language(raw)
    phrases = match_suspicious_phrases(raw)

    numeric = {
        "char_len": float(len(cleaned)),
        "token_count": float(len(tokens)),
        "lemma_count": float(len(lemmas)),
        "org_count": float(ner["counts"]["ORG"]),
        "money_count": float(ner["counts"]["MONEY"]),
        "gpe_count": float(ner["counts"]["GPE"]),
        "person_count": float(ner["counts"]["PERSON"]),
        "missing_org": 1.0 if ner["missing_org"] else 0.0,
        "polarity": float(sentiment["polarity"]),
        "subjectivity": float(sentiment["subjectivity"]),
        "hype_index": float(sentiment["hype_index"]),
        "urgency_score": float(urgency["urgency_score"]),
        "manipulation_score": float(manipulation["manipulation_score"]),
        "phrase_risk_score": float(phrases["phrase_risk_score"]),
    }

    signals = (
        sentiment["hype_index"],
        urgency["urgency_score"],
        manipulation["manipulation_score"],
        phrases["phrase_risk_score"],
    )
    avg_signal = sum(signals) / len(signals)
    peak_signal = max(signals)
    nlp_risk_score = round(min(1.0, 0.5 * peak_signal + 0.5 * avg_signal), 3)

    return {
        "cleaned_text": cleaned,
        "lemmas": lemmas,
        "ner": ner,
        "sentiment": sentiment,
        "urgency": urgency,
        "manipulation": manipulation,
        "phrases": phrases,
        "numeric_features": numeric,
        "nlp_risk_score": nlp_risk_score,
    }


def extract_numeric_vector(text: str | None) -> list[float]:
    """Return ordered dense numeric feature vector matching NUMERIC_FEATURE_NAMES."""
    features = extract_nlp_features(text)["numeric_features"]
    return [features[name] for name in NUMERIC_FEATURE_NAMES]
