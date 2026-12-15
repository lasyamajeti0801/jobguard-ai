"""Structured risk factor breakdown builder mapping raw flags to human categories."""

from __future__ import annotations

from typing import Any, Iterable

FLAG_CATALOG: dict[str, tuple[str, str, str]] = {
    # Financial
    "ADVANCE_PAYMENT_REQUEST": ("Financial", "HIGH", "Requests upfront payment, fee, or gift-card/wire transfer."),
    "BANK_AND_CHECK_SCAM": ("Financial", "HIGH", "Solicits bank login/routing details or check-cashing purchases."),
    "TRAINING_FEE_SCAM": ("Financial", "HIGH", "Requires applicant-paid software licenses or pre-hire bootcamps."),
    "UNREALISTIC_SALARY": ("Financial", "HIGH", "Advertises unrealistic compensation or get-rich-quick claims."),
    "SALARY_OUTLIER": ("Financial", "MEDIUM", "Declared salary exceeds market norms for stated role/type."),
    # Urgency & Manipulation
    "URGENT_RECRUITMENT": ("Urgency", "MEDIUM", "Uses high-pressure deadlines or artificial slot scarcity."),
    "FAKE_INTERVIEW": ("Urgency", "HIGH", "Promises instant hire or text-only messaging interview."),
    "FAKE_OFFER_LETTER": ("Urgency", "HIGH", "Contains unverified offer-letter templates or payment deadlines."),
    "WFH_TASK_RESHIP_SCAM": ("Urgency", "HIGH", "Matches package-reshipping or artificial click-task patterns."),
    "FAKE_INTERNSHIP": ("Urgency", "MEDIUM", "Matches paid-certificate internship or ambassador trap cues."),
    # Domain & URL
    "TYPOSQUATTING_LOOKALIKE_DOMAIN": ("Domain", "HIGH", "Application link mimics a known corporate brand domain."),
    "BRAND_IMPERSONATION_IN_URL": ("Domain", "HIGH", "Embeds a known brand name inside an unrelated domain."),
    "CHAINED_EXTERNAL_REDIRECT": ("Domain", "HIGH", "Query parameter chains an external redirect target."),
    "OPAQUE_URL_SHORTENER": ("Domain", "MEDIUM", "Conceals destination domain behind a URL shortener."),
    "COMPANY_EMAIL_DOMAIN_MISMATCH": ("Domain", "HIGH", "Recruiter email domain differs from declared company domain."),
    "DISPOSABLE_EMAIL_DOMAIN": ("Domain", "HIGH", "Uses a disposable temporary email service."),
    "CORPORATE_CLAIM_FREE_WEBMAIL": ("Domain", "MEDIUM", "Uses free webmail while claiming a corporate organization."),
    "NON_HTTPS_LINK": ("Domain", "LOW", "Application link lacks HTTPS transport security."),
    # Identity & Contact
    "IDENTITY_THEFT_ATTEMPT": ("Identity", "HIGH", "Requests SSN, passport, or government ID selfie pre-hire."),
    "MESSAGING_APP_CONTACT": ("Identity", "MEDIUM", "Directs candidates to unverified messaging apps (WhatsApp/Telegram)."),
    "ANONYMOUS_VOIP_CONTACT": ("Identity", "MEDIUM", "Uses anonymous VoIP/burner contact patterns."),
    "MISSING_COMPANY_PROFILE": ("Identity", "LOW", "Posting omits company description or organizational background."),
}


def build_risk_factor_breakdown(
    flags: Iterable[str],
    *,
    evidence_map: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Translate raw feature/flag codes into categorized risk factors with severity & evidence."""
    ev_lookup = evidence_map or {}
    factors: list[dict[str, Any]] = []
    seen: set[str] = set()

    for code in flags:
        norm = str(code).strip().upper()
        if not norm or norm in seen:
            continue
        seen.add(norm)
        category, severity, default_desc = FLAG_CATALOG.get(
            norm,
            ("General", "LOW", f"Detected risk indicator: {norm.replace('_', ' ').lower()}."),
        )
        snippet = ev_lookup.get(norm) or default_desc
        factors.append(
            {
                "code": norm,
                "category": category,
                "severity": severity,
                "summary": default_desc,
                "evidence_snippet": snippet,
            }
        )

    severity_rank = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    factors.sort(key=lambda item: (severity_rank.get(item["severity"], 3), item["category"], item["code"]))
    return factors
