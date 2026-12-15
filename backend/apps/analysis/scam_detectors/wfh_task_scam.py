"""Work-from-home, package reshipping, envelope stuffing, and fake task scam detector."""

from __future__ import annotations

import re
from typing import Any

from apps.analysis.scam_detectors import build_scam_detector_result, extract_pattern_spans

WFH_TASK_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("PACKAGE_RESHIPPING", re.compile(r"\b(package\s+reshipping|reship\s+packages|forward\s+packages\s+from\s+home|receive\s+and\s+forward\s+parcels)\b", re.IGNORECASE)),
    ("ENVELOPE_STUFFING", re.compile(r"\b(envelope\s+stuffing|stuff\s+envelopes\s+from\s+home)\b", re.IGNORECASE)),
    ("FAKE_APP_MERCHANT_TASK", re.compile(r"\b(rate\s+apps\s+for\s+cash|boost\s+merchant\s+orders|recharge\s+usdt\s+for\s+commissions|click\s+tasks\s+daily)\b", re.IGNORECASE)),
    ("NO_SKILLS_HOME_TYPING", re.compile(r"\b(retype\s+images\s+from\s+home|simple\s+copy[- ]paste\s+jobs?\s+from\s+home)\b", re.IGNORECASE)),
)


def detect_wfh_task_scam(text: str | None) -> dict[str, Any]:
    """Flag reshipping, envelope-stuffing, and fake task scams without penalizing remote tech jobs."""
    spans = extract_pattern_spans(text, WFH_TASK_PATTERNS)
    return build_scam_detector_result("WFH_TASK_RESHIP_SCAM", spans)
