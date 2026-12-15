"""Fake interview invitation detector (Telegram/chat-only, instant offer, paid slots)."""

from __future__ import annotations

import re
from typing import Any

from apps.analysis.scam_detectors import extract_pattern_spans

FAKE_INTERVIEW_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("TEXT_ONLY_CHAT_INTERVIEW", re.compile(r"\b(telegram|whatsapp|hangouts|signal|text[- ]only|chat[- ]only)\s+(interview|screening|hr\s+round)\b", re.IGNORECASE)),
    ("OFF_PLATFORM_INTERVIEW_HANDLE", re.compile(r"\binterview\s+(via|on|through)\s+(telegram|whatsapp|google\s*hangouts)\b", re.IGNORECASE)),
    ("INSTANT_NO_SCREENING_HIRE", re.compile(r"\b(instant\s+(hire|job\s+offer)|no\s+interview\s+(required|needed)|hired\s+immediately\s+after\s+chat)\b", re.IGNORECASE)),
    ("PAID_INTERVIEW_SLOT", re.compile(r"\b(pay\s+for\s+interview|interview\s+(slot|booking|scheduling)\s+fee)\b", re.IGNORECASE)),
)
LEGIT_VIDEO_INTERVIEW_RE = re.compile(
    r"\b(zoom|microsoft\s+teams|google\s+meet|technical\s+interview|panel\s+interview)\b",
    re.IGNORECASE,
)


def detect_fake_interview_scam(text: str | None) -> dict[str, Any]:
    """Detect suspicious fake interview patterns while tolerating legitimate video interviews."""
    raw = text or ""
    spans = extract_pattern_spans(raw, FAKE_INTERVIEW_PATTERNS)
    has_legit_video = bool(LEGIT_VIDEO_INTERVIEW_RE.search(raw))

    detected = len(spans) > 0
    raw_score = 0.45 * len({s["tag"] for s in spans}) + 0.15 * len(spans)
    if has_legit_video and len(spans) == 1 and spans[0]["tag"] != "PAID_INTERVIEW_SLOT":
        raw_score *= 0.6
    score = min(1.0, round(raw_score, 3)) if detected else 0.0

    return {
        "category": "FAKE_INTERVIEW",
        "detected": detected,
        "score": score,
        "severity": "HIGH" if score >= 0.6 else ("MEDIUM" if detected else "NONE"),
        "legitimate_video_cues_present": has_legit_video,
        "matches": spans,
    }
