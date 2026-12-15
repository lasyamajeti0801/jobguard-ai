"""Suspicious recruiter contact pattern analyzer (VoIP, messaging-only, country mismatches)."""

from __future__ import annotations

import re
from typing import Any

MESSAGING_ONLY_RE = re.compile(
    r"\b(whatsapp|telegram|signal|viber|wickr|hangouts|t\.me/|wa\.me/)\b",
    re.IGNORECASE,
)
VOIP_HINT_RE = re.compile(
    r"\b(google\s*voice|textnow|burner\s*phone|voip\s*number|whatsapp\s*only|telegram\s*only)\b",
    re.IGNORECASE,
)
OFF_PLATFORM_REDIRECT_RE = re.compile(
    r"\b(dm\s+me\s+on|message\s+on\s+telegram|reach\s+out\s+via\s+whatsapp|chat\s+on\s+telegram)\b",
    re.IGNORECASE,
)

COUNTRY_PREFIX_MAP: dict[str, tuple[str, ...]] = {
    "+1": ("us", "usa", "united states", "canada"),
    "+44": ("uk", "united kingdom", "london", "manchester"),
    "+91": ("india", "bengaluru", "bangalore", "hyderabad", "mumbai", "delhi"),
    "+61": ("australia", "sydney", "melbourne"),
    "+49": ("germany", "berlin", "munich"),
    "+234": ("nigeria", "lagos", "abuja"),
}


def analyze_recruiter_contact_patterns(
    phone_number: str | None = "",
    contact_notes: str | None = "",
    declared_location: str | None = "",
) -> dict[str, Any]:
    """Identify anonymous messaging-only handles, VoIP hints, and country code mismatches."""
    phone = (phone_number or "").strip()
    notes = (contact_notes or "").strip()
    location = (declared_location or "").strip().lower()
    combined = f"{phone} {notes}".strip()

    flags: list[str] = []
    indicators: list[dict[str, str]] = []
    penalty = 0.0

    if MESSAGING_ONLY_RE.search(combined):
        flags.append("MESSAGING_APP_CONTACT")
        indicators.append({"type": "MESSAGING_APP_CONTACT", "detail": "Messaging app handle detected in recruiter contact."})
        penalty += 20.0

    if VOIP_HINT_RE.search(combined):
        flags.append("ANONYMOUS_VOIP_CONTACT")
        indicators.append({"type": "ANONYMOUS_VOIP_CONTACT", "detail": "Anonymous VoIP/burner contact hint detected."})
        penalty += 20.0

    if OFF_PLATFORM_REDIRECT_RE.search(notes):
        flags.append("OFF_PLATFORM_REDIRECT")
        indicators.append({"type": "OFF_PLATFORM_REDIRECT", "detail": "Off-platform chat redirect instruction detected."})
        penalty += 20.0

    if phone.startswith("+") and location:
        matched_prefix = next((p for p in sorted(COUNTRY_PREFIX_MAP, key=len, reverse=True) if phone.startswith(p)), None)
        if matched_prefix:
            expected_places = COUNTRY_PREFIX_MAP[matched_prefix]
            known_other_places = [
                place
                for prefix, places in COUNTRY_PREFIX_MAP.items()
                if prefix != matched_prefix
                for place in places
            ]
            mentions_other = any(re.search(rf"\b{re.escape(p)}\b", location) for p in known_other_places)
            mentions_expected = any(re.search(rf"\b{re.escape(p)}\b", location) for p in expected_places)
            if mentions_other and not mentions_expected:
                flags.append("PHONE_LOCATION_COUNTRY_MISMATCH")
                indicators.append(
                    {
                        "type": "PHONE_LOCATION_COUNTRY_MISMATCH",
                        "detail": f"Phone prefix {matched_prefix} conflicts with declared location '{declared_location}'.",
                    }
                )
                penalty += 20.0

    return {
        "flags": sorted(set(flags)),
        "indicators": indicators,
        "risk_penalty": min(60.0, round(penalty, 2)),
    }
