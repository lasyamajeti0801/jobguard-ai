"""Fake internship, paid certificate mill, and campus ambassador trap detector."""

from __future__ import annotations

import re
from typing import Any

from apps.analysis.scam_detectors import build_scam_detector_result, extract_pattern_spans

FAKE_INTERNSHIP_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("PAID_CERTIFICATE_MILL", re.compile(r"\b(pay\s+for\s+(internship|completion)\s+certificate|paid\s+internship\s+certificate|certificate\s+issuance\s+fee)\b", re.IGNORECASE)),
    ("PAY_TO_INTERN", re.compile(r"\b(internship\s+(registration|enrollment|seat)\s+fee|pay\s+to\s+(join|start)\s+internship|unpaid\s+internship\s+with\s+mandatory\s+fee)\b", re.IGNORECASE)),
    ("CAMPUS_AMBASSADOR_TRAP", re.compile(r"\b(campus\s+ambassador.{0,45}(refer\s+\d+\s+students|sell\s+courses|membership\s+quota|commission\s+only))\b", re.IGNORECASE)),
    ("STUDENT_PAYS_MENTORSHIP", re.compile(r"\b(student\s+must\s+pay\s+for\s+mentorship|pay[- ]to[- ]train\s+internship)\b", re.IGNORECASE)),
)


def detect_fake_internship_scam(text: str | None) -> dict[str, Any]:
    """Detect pay-to-train internship traps and paid-certificate mills."""
    spans = extract_pattern_spans(text, FAKE_INTERNSHIP_PATTERNS)
    return build_scam_detector_result("FAKE_INTERNSHIP", spans)
