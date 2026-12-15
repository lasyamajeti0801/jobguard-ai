"""Recruiter reputation scoring engine aggregating verification, posting history, and reports."""

from __future__ import annotations

from typing import Any

from apps.jobs.models import JobPosting
from apps.recruiters.models import RecruiterProfile, VerificationStatus

VERIFICATION_BASE_SCORE: dict[str, float] = {
    VerificationStatus.VERIFIED: 75.0,
    VerificationStatus.PENDING: 50.0,
    VerificationStatus.FLAGGED: 25.0,
    VerificationStatus.REJECTED: 10.0,
}


def compute_recruiter_reputation(
    profile: RecruiterProfile,
    confirmed_fraud_reports: int = 0,
    dismissed_reports: int = 0,
) -> dict[str, Any]:
    """Compute 0-100 reputation score deterministically from verification, jobs, and reports."""
    base = VERIFICATION_BASE_SCORE.get(profile.verification_status, 50.0)

    postings = list(JobPosting.objects.filter(submitted_by=profile.user).only("completeness_score", "consistency_flags"))
    total_postings = len(postings)
    avg_structural_risk = 0.0
    avg_completeness = 0.0
    history_adjustment = 0.0

    if total_postings > 0:
        risk_vals = [
            float((p.consistency_flags or {}).get("structural_risk_score", 0.0))
            for p in postings
        ]
        comp_vals = [float(p.completeness_score or 0.0) for p in postings]
        avg_structural_risk = sum(risk_vals) / total_postings
        avg_completeness = sum(comp_vals) / total_postings

        # Clean, complete postings boost reputation; high-risk postings reduce it
        if avg_structural_risk < 0.25 and avg_completeness >= 70.0:
            history_adjustment += min(15.0, total_postings * 3.0)
        elif avg_structural_risk >= 0.5:
            history_adjustment -= min(30.0, avg_structural_risk * 35.0)

    report_penalty = max(0, int(confirmed_fraud_reports)) * 22.0
    dismissed_bonus = min(5.0, max(0, int(dismissed_reports)) * 1.5)

    reputation = round(
        max(0.0, min(100.0, base + history_adjustment + dismissed_bonus - report_penalty)),
        2,
    )
    return {
        "reputation_score": reputation,
        "verification_base": base,
        "total_postings": total_postings,
        "avg_structural_risk": round(avg_structural_risk, 3),
        "avg_completeness": round(avg_completeness, 2),
        "history_adjustment": round(history_adjustment, 2),
        "confirmed_fraud_reports": max(0, int(confirmed_fraud_reports)),
        "report_penalty": round(report_penalty, 2),
    }
