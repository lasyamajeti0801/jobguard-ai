"""Bank account login, credit card verification, and check-cashing scam detector."""

from __future__ import annotations

import re
from typing import Any

from apps.analysis.scam_detectors import build_scam_detector_result, extract_pattern_spans

BANK_CHECK_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("BANK_LOGIN_PHISHING", re.compile(r"\b(bank\s+(login|username|password|pin)|online\s+banking\s+credentials)\b", re.IGNORECASE)),
    ("CHECK_CASHING_EQUIPMENT_SCAM", re.compile(r"\b(deposit\s+(this|the)\s+check|mobile\s+check\s+deposit|check\s+cashing|buy\s+equipment\s+from\s+our\s+vendor|send\s+back\s+the\s+remaining\s+balance)\b", re.IGNORECASE)),
    ("CREDIT_CARD_VERIFICATION_TRAP", re.compile(r"\b(verify\s+your\s+(credit|debit)\s+card|credit\s+card\s+for\s+payroll\s+verification|cvv\s+and\s+expiry)\b", re.IGNORECASE)),
    ("PREHIRE_ROUTING_NUMBER", re.compile(r"\b(send|provide|email)\s+(your\s+)?(bank\s+account\s+and\s+routing\s+number|routing\s+number)\s+(before|prior\s+to)\s+(interview|offer)\b", re.IGNORECASE)),
)


def detect_bank_info_scam(text: str | None) -> dict[str, Any]:
    """Detect check-cashing equipment scams and pre-hire bank/card phishing."""
    spans = extract_pattern_spans(text, BANK_CHECK_PATTERNS)
    return build_scam_detector_result("BANK_AND_CHECK_SCAM", spans, tag_weight=0.55)
