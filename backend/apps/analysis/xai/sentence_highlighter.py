"""Suspicious sentence highlighting engine with exact character offsets and reason tags."""

from __future__ import annotations

import re
from typing import Any, Sequence

from apps.analysis.scam_detectors.aggregator import classify_scam_typologies

SENTENCE_SPAN_RE = re.compile(r"[^\n.!?]+(?:[.!?]+|$)")


def split_sentences_with_offsets(text: str | None) -> list[dict[str, Any]]:
    """Split text into trimmed sentences while preserving exact [start, end) character offsets."""
    raw = text or ""
    results: list[dict[str, Any]] = []
    for match in SENTENCE_SPAN_RE.finditer(raw):
        snippet = match.group(0)
        leading_ws = len(snippet) - len(snippet.lstrip())
        trailing_ws = len(snippet) - len(snippet.rstrip())
        start = match.start() + leading_ws
        end = match.end() - trailing_ws
        if start < end:
            results.append({"sentence": raw[start:end], "start": start, "end": end})
    return results


def highlight_suspicious_sentences(
    text: str | None,
    *,
    lime_token_weights: Sequence[dict[str, Any]] | None = None,
    min_score: float = 0.2,
) -> list[dict[str, Any]]:
    """Score sentences via scam detectors and LIME weights, returning sorted highlights."""
    raw = text or ""
    if not raw.strip():
        return []

    token_map = {
        str(item["token"]).lower(): max(0.0, float(item.get("weight", 0.0)))
        for item in (lime_token_weights or [])
        if float(item.get("weight", 0.0)) > 0
    }

    highlights: list[dict[str, Any]] = []
    for seg in split_sentences_with_offsets(raw):
        sent = seg["sentence"]
        scam = classify_scam_typologies(sent)
        scam_score = float(scam["overall_scam_score"]) / 100.0

        words = set(re.findall(r"[a-z0-9]+", sent.lower()))
        lime_boost = min(0.45, sum(token_map.get(w, 0.0) for w in words))

        combined = min(1.0, round(max(scam_score, lime_boost) + (0.15 if scam_score > 0 and lime_boost > 0 else 0.0), 3))
        if combined < min_score:
            continue

        reason_tag = scam["scam_categories"][0] if scam["scam_categories"] else "HIGH_WEIGHT_TOKENS"
        highlights.append(
            {
                "sentence": sent,
                "start": seg["start"],
                "end": seg["end"],
                "risk_score": combined,
                "reason_tag": reason_tag,
                "categories": scam["scam_categories"],
            }
        )

    highlights.sort(key=lambda item: (-item["risk_score"], item["start"]))
    return highlights
