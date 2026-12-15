"""Unified recruiter risk assessment orchestrating all Module 6 verification signals."""

from __future__ import annotations

from typing import Any, Callable

from apps.recruiters.models import RecruiterProfile, VerificationStatus
from apps.recruiters.services.company_validator import validate_company_info
from apps.recruiters.services.consistency import check_company_domain_consistency
from apps.recruiters.services.contact_patterns import analyze_recruiter_contact_patterns
from apps.recruiters.services.domain_verifier import verify_email_domain
from apps.recruiters.services.duplicate_detector import detect_duplicate_recruiters
from apps.recruiters.services.email_classifier import classify_recruiter_email
from apps.recruiters.services.reputation import compute_recruiter_reputation

RECRUITER_DISCLAIMER = (
    "Recruiter risk scores are probabilistic trust indicators for decision support "
    "and do not constitute definitive proof of fraud."
)


def resolve_verification_badge(profile: RecruiterProfile, risk_score: float) -> str:
    """Derive human-readable verification badge from status and calibrated risk score."""
    if profile.verification_status == VerificationStatus.REJECTED:
        return "REJECTED"
    if profile.verification_status == VerificationStatus.FLAGGED or risk_score >= 65.0:
        return "HIGH_RISK_FLAGGED"
    if profile.verification_status == VerificationStatus.VERIFIED and risk_score < 35.0:
        return "VERIFIED_CORPORATE"
    return "PENDING_REVIEW"


def assess_recruiter_risk(
    profile: RecruiterProfile,
    confirmed_fraud_reports: int = 0,
    dismissed_reports: int = 0,
    lookup_fn: Callable[[str, float], tuple[bool, str]] | None = None,
) -> dict[str, Any]:
    """Run all domain, email, company, reputation, duplicate, and contact checks."""
    company = profile.company
    work_email = profile.work_email or profile.user.email
    claimed_company = company.name if company else ""
    official_domain = company.official_domain if company else ""
    website_url = company.website_url if company else ""

    domain_res = verify_email_domain(work_email, lookup_fn=lookup_fn)
    consistency_res = check_company_domain_consistency(work_email, official_domain, website_url)
    email_res = classify_recruiter_email(work_email, claimed_company=claimed_company)
    company_res = validate_company_info(profile)
    rep_res = compute_recruiter_reputation(
        profile,
        confirmed_fraud_reports=confirmed_fraud_reports,
        dismissed_reports=dismissed_reports,
    )
    dup_res = detect_duplicate_recruiters(profile)
    contact_res = analyze_recruiter_contact_patterns(
        phone_number=profile.phone_number,
        contact_notes=company.bio if company else "",
        declared_location="",
    )

    raw_penalty = (
        domain_res["risk_penalty"] * 0.45
        + consistency_res["risk_penalty"] * 0.65
        + email_res["risk_penalty"] * 0.85
        + company_res["risk_penalty"] * 0.50
        + dup_res["risk_penalty"] * 0.70
        + contact_res["risk_penalty"] * 0.50
    )
    reputation_offset = (50.0 - rep_res["reputation_score"]) * 0.40
    risk_score = round(max(0.0, min(100.0, raw_penalty + max(-15.0, reputation_offset))), 2)

    all_flags = sorted(
        set(
            consistency_res["flags"]
            + email_res["flags"]
            + company_res["flags"]
            + dup_res["reasons"]
            + contact_res["flags"]
        )
    )
    indicators_payload: dict[str, Any] = {
        "flags": all_flags,
        "domain_verification": domain_res,
        "domain_consistency": consistency_res,
        "email_classification": email_res,
        "company_validation": company_res,
        "reputation": rep_res,
        "duplicate_detection": dup_res,
        "contact_patterns": contact_res,
    }

    profile.email_domain = domain_res["domain"]
    profile.is_disposable_email = email_res["is_disposable"]
    profile.domain_matches_company = consistency_res["matches"]
    profile.reputation_score = rep_res["reputation_score"]
    profile.risk_score = risk_score
    profile.risk_indicators = indicators_payload
    profile.save(
        update_fields=[
            "email_domain",
            "is_disposable_email",
            "domain_matches_company",
            "reputation_score",
            "risk_score",
            "risk_indicators",
            "updated_at",
        ]
    )

    badge = resolve_verification_badge(profile, risk_score)
    return {
        "recruiter_id": str(profile.id),
        "company_name": claimed_company,
        "verification_status": profile.verification_status,
        "verification_badge": badge,
        "risk_score": risk_score,
        "reputation_score": rep_res["reputation_score"],
        "is_disposable_email": profile.is_disposable_email,
        "domain_matches_company": profile.domain_matches_company,
        "duplicate_cluster_id": dup_res["duplicate_cluster_id"],
        "flags": all_flags,
        "indicators": indicators_payload,
        "disclaimer": RECRUITER_DISCLAIMER,
    }
