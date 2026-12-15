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


def build_scam_detector_result(
    category: str,
    spans: list[dict[str, Any]],
    *,
    tag_weight: float = 0.45,
    span_weight: float = 0.15,
    high_threshold: float = 0.6,
) -> dict[str, Any]:
    """Compute standardized scam detector payload from extracted pattern spans."""
    detected = len(spans) > 0
    unique_tags = len({s["tag"] for s in spans})
    score = min(1.0, round(tag_weight * unique_tags + span_weight * len(spans), 3)) if detected else 0.0
    return {
        "category": category,
        "detected": detected,
        "score": score,
        "severity": "HIGH" if score >= high_threshold else ("MEDIUM" if detected else "NONE"),
        "matches": spans,
    }
