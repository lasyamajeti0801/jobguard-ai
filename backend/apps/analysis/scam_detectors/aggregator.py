"""Multi-label recruitment scam typology aggregator combining #071-#079 + urgency cues."""

from __future__ import annotations

import re
from typing import Any

from apps.analysis.scam_detectors import build_scam_detector_result, extract_pattern_spans
from apps.analysis.scam_detectors.advance_payment import detect_advance_payment_scam
from apps.analysis.scam_detectors.bank_info import detect_bank_info_scam
from apps.analysis.scam_detectors.fake_internship import detect_fake_internship_scam
from apps.analysis.scam_detectors.fake_interview import detect_fake_interview_scam
from apps.analysis.scam_detectors.fake_offer_letter import detect_fake_offer_letter_cues
from apps.analysis.scam_detectors.identity_theft import detect_identity_theft_scam
from apps.analysis.scam_detectors.training_fee import detect_training_fee_scam
from apps.analysis.scam_detectors.unrealistic_salary import detect_unrealistic_salary_scam
from apps.analysis.scam_detectors.wfh_task_scam import detect_wfh_task_scam

URGENCY_SCARCITY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("TIME_PRESSURE_DEADLINE", re.compile(r"\b(apply\s+within\s+\d+\s+(hours?|minutes?)|respond\s+immediately|offer\s+expires\s+today)\b", re.IGNORECASE)),
    ("ARTIFICIAL_SCARCITY", re.compile(r"\b(only\s+\d+\s+(spots?|seats?|slots?)\s+left|limited\s+slots?\s+available|first[- ]come\s+immediate\s+hire)\b", re.IGNORECASE)),
    ("URGENT_HIRING_HYPE", re.compile(r"\b(urgent\s+hiring[!]*|immediate\s+start\s+today|hiring\s+urgently\s+now)\b", re.IGNORECASE)),
)

SCAM_TYPOLOGY_DISCLAIMER = (
    "Scam typology indicators are probabilistic signals for decision support "
    "and do not constitute definitive proof of fraud."
)


def detect_urgent_recruitment(text: str | None) -> dict[str, Any]:
    """Detect high-pressure urgency and artificial scarcity recruitment language."""
    spans = extract_pattern_spans(text, URGENCY_SCARCITY_PATTERNS)
    return build_scam_detector_result("URGENT_RECRUITMENT", spans)


def classify_scam_typologies(
    text: str | None,
    *,
    title: str = "",
    salary_min: float | None = None,
    salary_max: float | None = None,
    currency: str = "USD",
    employment_type: str = "UNKNOWN",
) -> dict[str, Any]:
    """Run all Module 8 scam detectors and aggregate triggered labels & scores."""
    raw = text or ""
    combined = f"{title}\n{raw}".strip() if title else raw

    results: list[dict[str, Any]] = [
        detect_advance_payment_scam(combined),
        detect_fake_interview_scam(combined),
        detect_unrealistic_salary_scam(
            combined,
            title=title,
            salary_min=salary_min,
            salary_max=salary_max,
            currency=currency,
            employment_type=employment_type,
        ),
        detect_wfh_task_scam(combined),
        detect_fake_internship_scam(combined),
        detect_training_fee_scam(combined),
        detect_identity_theft_scam(combined),
        detect_bank_info_scam(combined),
        detect_fake_offer_letter_cues(combined),
        detect_urgent_recruitment(combined),
    ]

    triggered = [res for res in results if res["detected"]]
    categories = [res["category"] for res in triggered]

    if not triggered:
        overall_score = 0.0
    else:
        max_sub = max(float(res["score"]) for res in triggered)
        multi_bonus = min(0.35, 0.12 * (len(triggered) - 1))
        overall_score = round(min(1.0, max_sub + multi_bonus) * 100.0, 2)

    all_spans = [
        {**span, "category": res["category"]}
        for res in triggered
        for span in res.get("matches", [])
    ]
    all_spans.sort(key=lambda item: item.get("start", 0))

    return {
        "scam_categories": categories,
        "overall_scam_score": overall_score,
        "triggered_count": len(triggered),
        "detector_breakdown": {res["category"]: res for res in results},
        "matched_spans": all_spans,
        "disclaimer": SCAM_TYPOLOGY_DISCLAIMER,
    }
