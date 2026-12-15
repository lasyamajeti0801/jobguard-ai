"""Recruitment text sentiment polarity, subjectivity, and hype index scorer."""

from __future__ import annotations

import re
from typing import Any

POSITIVE_WORDS = frozenset(
    {
        "amazing", "awesome", "best", "bonus", "dream", "easy", "exciting", "extraordinary",
        "fantastic", "fast", "flexible", "free", "great", "guaranteed", "huge", "instant",
        "lucrative", "opportunity", "perfect", "profitable", "quick", "rewarding", "simple",
        "success", "unlimited", "wealth", "wonderful",
    }
)
NEGATIVE_WORDS = frozenset(
    {
        "penalty", "forfeit", "suspend", "terminated", "lose", "miss", "risk", "fail",
        "rejected", "cancelled", "blocked", "warning", "debt", "fee", "charge",
    }
)
HYPE_PHRASES = (
    "life changing",
    "life-changing",
    "unlimited earning",
    "unlimited income",
    "dream job",
    "easy money",
    "no experience needed",
    "guaranteed income",
    "make money fast",
)

WORD_RE = re.compile(r"[a-zA-Z]+(?:'[a-zA-Z]+)?")


def analyze_sentiment(text: str | None) -> dict[str, Any]:
    """Compute polarity [-1, 1], subjectivity [0, 1], and hype_index [0, 1]."""
    raw = (text or "").strip()
    if not raw:
        return {"polarity": 0.0, "subjectivity": 0.0, "hype_index": 0.0}

    words = WORD_RE.findall(raw.lower())
    total_words = max(1, len(words))
    pos_hits = sum(1 for w in words if w in POSITIVE_WORDS)
    neg_hits = sum(1 for w in words if w in NEGATIVE_WORDS)

    polarity = (pos_hits - neg_hits) / max(1, pos_hits + neg_hits) if (pos_hits + neg_hits) else 0.0
    subjectivity = min(1.0, (pos_hits + neg_hits) / (total_words * 0.25))

    lower_raw = raw.lower()
    hype_hits = sum(1 for phrase in HYPE_PHRASES if phrase in lower_raw)
    exclamations = raw.count("!")
    upper_words = sum(1 for tok in raw.split() if len(tok) >= 4 and tok.isupper())

    hype_index = min(
        1.0,
        0.25 * hype_hits + min(0.35, 0.08 * exclamations) + min(0.25, 0.08 * upper_words) + 0.15 * subjectivity,
    )

    return {
        "polarity": round(polarity, 3),
        "subjectivity": round(subjectivity, 3),
        "hype_index": round(hype_index, 3),
    }
