"""Training fee, paid bootcamp, proprietary test, and software license scam detector."""

from __future__ import annotations

import re
from typing import Any

from apps.analysis.scam_detectors import build_scam_detector_result, extract_pattern_spans

TRAINING_FEE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("PAID_PREHIRE_BOOTCAMP", re.compile(r"\b(mandatory\s+(pre[- ]hire\s+)?(paid\s+)?training\s+fee|pay\s+for\s+(mandatory\s+)?bootcamp|paid\s+onboarding\s+course)\b", re.IGNORECASE)),
    ("PAID_SOFTWARE_LICENSE", re.compile(r"\b(pay\s+for\s+software\s+license|purchase\s+(proprietary\s+)?software\s+key|buy\s+required\s+software\s+from\s+our\s+vendor)\b", re.IGNORECASE)),
    ("PROPRIETARY_TEST_FEE", re.compile(r"\b(proprietary\s+(skill\s+)?test\s+fee|paid\s+background\s+or\s+assessment\s+portal|assessment\s+portal\s+charge)\b", re.IGNORECASE)),
    ("VENDOR_PORTAL_CHARGE", re.compile(r"\b(purchase\s+starter\s+kit|vendor\s+portal\s+(fee|charge)|pay\s+vendor\s+for\s+access)\b", re.IGNORECASE)),
)
EMPLOYER_PAID_TRAINING_RE = re.compile(
    r"\b(employer[- ]provided\s+training|company\s+(covers|pays\s+for)\s+all\s+training|fully\s+paid\s+onboarding\s+training)\b",
    re.IGNORECASE,
)


def detect_training_fee_scam(text: str | None) -> dict[str, Any]:
    """Detect applicant-paid training/license traps while preserving employer-funded training."""
    raw = text or ""
    spans = extract_pattern_spans(raw, TRAINING_FEE_PATTERNS)
    if EMPLOYER_PAID_TRAINING_RE.search(raw) and len(spans) == 0:
        return build_scam_detector_result("TRAINING_FEE_SCAM", [])
    return build_scam_detector_result("TRAINING_FEE_SCAM", spans)
