"""Location, remote-work consistency, and visa-bait analyzer."""

from __future__ import annotations

import re
from typing import Any

REMOTE_BODY_RE = re.compile(
    r"\b(work\s+from\s+anywhere|100%\s+remote|work\s+from\s+home\s+worldwide|any\s+country)\b",
    re.IGNORECASE,
)
ONSITE_BODY_RE = re.compile(
    r"\b(must\s+commute\s+daily|on-site\s+attendance\s+required|no\s+remote\s+work)\b",
    re.IGNORECASE,
)
VISA_FEE_RE = re.compile(
    r"\b(visa\s+processing\s+fee|pay\s+for\s+visa|relocation\s+deposit)\b",
    re.IGNORECASE,
)


def analyze_location_consistency(
    location: str,
    is_remote: bool,
    description: str = "",
) -> dict[str, Any]:
    """Verify location completeness and remote vs on-site consistency."""
    loc = (location or "").strip()
    body = description or ""
    flags: list[str] = []
    score = 0.0

    if not loc and not is_remote:
        flags.append("MISSING_LOCATION")
        score += 0.20

    if not is_remote and loc and "remote" not in loc.lower() and REMOTE_BODY_RE.search(body):
        flags.append("ONSITE_LOCATION_REMOTE_BODY_CONTRADICTION")
        score += 0.35

    if is_remote and ONSITE_BODY_RE.search(body):
        flags.append("REMOTE_FLAG_ONSITE_BODY_CONTRADICTION")
        score += 0.30

    if VISA_FEE_RE.search(body):
        flags.append("VISA_PROCESSING_FEE_BAIT")
        score += 0.45

    return {
        "location_risk_score": round(min(1.0, score), 3),
        "flags": flags,
        "has_location": bool(loc) or is_remote,
    }
