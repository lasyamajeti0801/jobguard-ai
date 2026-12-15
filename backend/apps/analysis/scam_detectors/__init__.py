"""Shared pattern-matching utilities for recruitment scam typology detectors."""

from __future__ import annotations

import re
from typing import Any, Sequence


def extract_pattern_spans(
    text: str | None,
    patterns: Sequence[tuple[str, re.Pattern[str]]],
) -> list[dict[str, Any]]:
    """Extract matched rule tags, text snippets, and character offsets."""
    raw = text or ""
    if not raw.strip():
        return []
    matches: list[dict[str, Any]] = []
    for tag, regex in patterns:
        for m in regex.finditer(raw):
            matches.append(
                {
                    "tag": tag,
                    "matched_text": m.group(0),
                    "start": m.start(),
                    "end": m.end(),
                }
            )
    return sorted(matches, key=lambda item: item["start"])
