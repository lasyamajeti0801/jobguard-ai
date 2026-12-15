"""Identity theft and sensitive pre-hire PII solicitation detector."""

from __future__ import annotations

import re
from typing import Any

from apps.analysis.scam_detectors import build_scam_detector_result, extract_pattern_spans

IDENTITY_THEFT_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("SSN_SOLICITATION", re.compile(r"\b(send|upload|provide|enter|email)\s+(your\s+)?(ssn|social\s+security\s+number)\b", re.IGNORECASE)),
    ("PASSPORT_OR_GOV_ID_SCAN", re.compile(r"\b(send|upload|attach|email)\s+(your\s+)?(passport\s+(copy|scan)|aadhaar\s+(card|number)|pan\s+card|national\s+id\s+scan)\b", re.IGNORECASE)),
    ("DRIVERS_LICENSE_SELFIE", re.compile(r"\b(driver'?s?\s+license\s+selfie|selfie\s+holding\s+(your\s+)?(id|passport|license))\b", re.IGNORECASE)),
    ("PREHIRE_TAX_IDENTITY_TRAP", re.compile(r"\b(complete\s+w-?4\s+with\s+ssn\s+before\s+interview|verify\s+identity\s+via\s+passport\s+photo)\b", re.IGNORECASE)),
)


def detect_identity_theft_scam(text: str | None) -> dict[str, Any]:
    """Trigger IDENTITY_THEFT_ATTEMPT alert when sensitive PII is solicited pre-hire."""
    spans = extract_pattern_spans(text, IDENTITY_THEFT_PATTERNS)
    return build_scam_detector_result(
        "IDENTITY_THEFT_ATTEMPT",
        spans,
        tag_weight=0.65,
        span_weight=0.15,
        high_threshold=0.6,
    )
