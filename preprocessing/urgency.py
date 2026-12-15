"""Urgency and artificial scarcity cue detector returning matched character spans."""

from __future__ import annotations

import re
from typing import Any

URGENCY_PATTERNS: tuple[tuple[str, re.Pattern[str], float], ...] = (
    (
        "TIME_PRESSURE_DEADLINE",
        re.compile(
            r"\b(?:within\s+\d+\s+(?:minutes?|hours?)|respond\s+immediately|reply\s+urgently|"
            r"offer\s+expires\s+today|by\s+tonight\s+or\s+forfeit)\b",
            re.IGNORECASE,
        ),
        0.35,
    ),
    (
        "ARTIFICIAL_SCARCITY",
        re.compile(
            r"\b(?:only\s+\d+\s+(?:slots?|spots?|positions?)\s+left|limited\s+(?:slots?|seats?|openings?)|"
            r"first\s+\d+\s+applicants?\s+only)\b",
            re.IGNORECASE,
        ),
        0.30,
    ),
    (
        "IMMEDIATE_JOIN_COERCION",
        re.compile(
            r"\b(?:immediate\s+(?:join|start|hire)|start\s+today|urgent\s+recruitment|"
            r"apply\s+right\s+now)\b",
            re.IGNORECASE,
        ),
        0.25,
    ),
)


def detect_urgency(text: str | None) -> dict[str, Any]:
    """Detect urgency/scarcity spans and return normalized 0-1 urgency_score."""
    raw = text or ""
    if not raw.strip():
        return {"urgency_score": 0.0, "matches": []}

    matches: list[dict[str, Any]] = []
    score = 0.0
    for category, pattern, weight in URGENCY_PATTERNS:
        found_in_cat = False
        for m in pattern.finditer(raw):
            matches.append(
                {
                    "category": category,
                    "text": m.group(0),
                    "start": m.start(),
                    "end": m.end(),
                }
            )
            found_in_cat = True
        if found_in_cat:
            score += weight

    return {
        "urgency_score": round(min(1.0, score), 3),
        "matches": sorted(matches, key=lambda item: item["start"]),
    }
