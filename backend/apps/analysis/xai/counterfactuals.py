"""Counterfactual 'what-if' explanation generator for flagged job analyses."""

from __future__ import annotations

from typing import Any, Iterable

COUNTERFACTUAL_ACTIONS: dict[str, tuple[str, float]] = {
    "ADVANCE_PAYMENT_REQUEST": (
        "Removing upfront fee, deposit, or wire/crypto payment demands would lower predicted risk significantly.",
        28.0,
    ),
    "BANK_AND_CHECK_SCAM": (
        "Eliminating check-cashing or pre-hire bank credential requests would substantially reduce fraud risk.",
        26.0,
    ),
    "IDENTITY_THEFT_ATTEMPT": (
        "Deferring SSN, passport, or government ID collection until post-offer onboarding would reduce identity risk.",
        25.0,
    ),
    "FAKE_INTERVIEW": (
        "Conducting a structured video or panel interview instead of chat-only messaging would lower risk.",
        18.0,
    ),
    "COMPANY_EMAIL_DOMAIN_MISMATCH": (
        "Using a verified corporate email matching the employer's official domain would improve trust score.",
        18.0,
    ),
    "DISPOSABLE_EMAIL_DOMAIN": (
        "Replacing the disposable inbox with an authentic corporate HR email would reduce recruiter risk.",
        22.0,
    ),
    "CORPORATE_CLAIM_FREE_WEBMAIL": (
        "Switching from free webmail to a corporate domain email would reduce impersonation risk.",
        15.0,
    ),
    "TYPOSQUATTING_LOOKALIKE_DOMAIN": (
        "Directing applicants to the authentic corporate domain instead of a lookalike URL would reduce phishing risk.",
        25.0,
    ),
    "OPAQUE_URL_SHORTENER": (
        "Replacing the shortened application link with the direct HTTPS corporate careers URL would improve transparency.",
        14.0,
    ),
    "UNREALISTIC_SALARY": (
        "Aligning stated compensation with market benchmarks and removing guaranteed-income claims would lower risk.",
        18.0,
    ),
    "URGENT_RECRUITMENT": (
        "Removing artificial 24-hour deadlines and scarcity claims would lower urgency risk.",
        12.0,
    ),
}


def generate_counterfactuals(
    risk_score: float,
    flags: Iterable[str],
    *,
    max_items: int = 3,
) -> list[dict[str, Any]]:
    """Compute 1-3 concrete minimal 'what-if' counterfactuals for flagged postings."""
    score = float(risk_score)
    if score < 20.0:
        return []

    candidates: list[tuple[float, str, str]] = []
    seen: set[str] = set()
    for code in flags:
        norm = str(code).strip().upper()
        if norm in seen or norm not in COUNTERFACTUAL_ACTIONS:
            continue
        seen.add(norm)
        statement, delta = COUNTERFACTUAL_ACTIONS[norm]
        candidates.append((delta, norm, statement))

    candidates.sort(key=lambda item: item[0], reverse=True)
    selected = candidates[:max_items]

    if not selected:
        estimated_new = max(0.0, round(score - 15.0, 1))
        return [
            {
                "flag": "GENERAL_VERIFICATION",
                "statement": "Providing complete company details, verified recruiter domain, and direct HTTPS application URLs would shift risk toward a lower band.",
                "estimated_risk_reduction": round(score - estimated_new, 1),
                "projected_score": estimated_new,
            }
        ]

    running_score = score
    out: list[dict[str, Any]] = []
    for delta, code, statement in selected:
        running_score = max(0.0, round(running_score - delta, 1))
        out.append(
            {
                "flag": code,
                "statement": statement,
                "estimated_risk_reduction": round(delta, 1),
                "projected_score": running_score,
            }
        )
    return out
