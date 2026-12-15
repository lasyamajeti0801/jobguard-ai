"""Manipulative, coercive, secrecy, and guaranteed-income language detector."""

from __future__ import annotations

import re
from typing import Any

MANIPULATION_RULES: tuple[tuple[str, re.Pattern[str], float], ...] = (
    (
        "GUARANTEED_INCOME_PROMISE",
        re.compile(
            r"\b(?:guaranteed\s+(?:income|earnings|salary|profit)|100%\s+risk[\s-]free|"
            r"effortless\s+income|financial\s+freedom\s+overnight)\b",
            re.IGNORECASE,
        ),
        0.35,
    ),
    (
        "SECRECY_OFF_PLATFORM",
        re.compile(
            r"\b(?:keep\s+this\s+(?:strictly\s+)?confidential|do\s+not\s+contact\s+the\s+company|"
            r"message\s+(?:only|strictly)\s+on\s+(?:telegram|whatsapp)|strictly\s+private\s+offer)\b",
            re.IGNORECASE,
        ),
        0.35,
    ),
    (
        "FLATTERY_FAST_SELECTION",
        re.compile(
            r"\b(?:specially\s+selected|pre[\s-]approved\s+(?:without|for\s+immediate)\s+(?:an\s+)?interview|"
            r"you\s+are\s+already\s+hired|no\s+interview\s+required)\b",
            re.IGNORECASE,
        ),
        0.30,
    ),
    (
        "AUTHORITY_COERCION",
        re.compile(
            r"\b(?:failure\s+to\s+pay\s+forfeits|mandatory\s+(?:onboarding|compliance)\s+deposit|"
            r"legal\s+action\s+if\s+declined)\b",
            re.IGNORECASE,
        ),
        0.40,
    ),
)


def detect_manipulative_language(text: str | None) -> dict[str, Any]:
    """Detect manipulative/coercive recruitment language while avoiding benign hiring terms."""
    raw = text or ""
    if not raw.strip():
        return {"manipulation_score": 0.0, "categories": [], "matches": []}

    categories: list[str] = []
    matches: list[dict[str, Any]] = []
    score = 0.0

    for label, pattern, weight in MANIPULATION_RULES:
        found = list(pattern.finditer(raw))
        if found:
            categories.append(label)
            score += weight
            for m in found:
                matches.append(
                    {
                        "category": label,
                        "text": m.group(0),
                        "start": m.start(),
                        "end": m.end(),
                    }
                )

    return {
        "manipulation_score": round(min(1.0, score), 3),
        "categories": categories,
        "matches": matches,
    }
