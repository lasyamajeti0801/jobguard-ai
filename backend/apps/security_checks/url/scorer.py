"""Calibrated URL and phishing risk scorer combining all Module 7 detectors."""

from __future__ import annotations

from typing import Any

from apps.security_checks.url.brand_impersonation import detect_brand_impersonation
from apps.security_checks.url.domain_patterns import detect_suspicious_domain_patterns
from apps.security_checks.url.lexical import decompose_url
from apps.security_checks.url.phishing_paths import detect_malicious_link_indicators
from apps.security_checks.url.redirects import analyze_redirect_risk
from apps.security_checks.url.shorteners import detect_url_shortener
from apps.security_checks.url.similarity import detect_typosquatting
from apps.security_checks.url.threat_intel import ThreatIntelAdapter, inspect_url_sandboxed
from apps.security_checks.url.transport import check_transport_security

URL_RISK_DISCLAIMER = (
    "URL risk scores are probabilistic phishing indicators for decision support "
    "and do not constitute definitive proof of malicious intent."
)


def classify_url_risk_band(score: float) -> str:
    """Map calibrated 0-100 score onto 5-tier risk band."""
    if score < 20.0:
        return "LOW_RISK"
    if score < 40.0:
        return "MODERATE_RISK"
    if score < 60.0:
        return "SUSPICIOUS"
    if score < 80.0:
        return "HIGH_RISK"
    return "VERY_HIGH_RISK"


def score_url_risk(
    raw_url: str,
    declared_company_name: str = "",
    expected_domain: str = "",
    threat_intel: ThreatIntelAdapter | None = None,
) -> dict[str, Any]:
    """Combine all static URL & phishing detectors into a calibrated 0-100 score."""
    lex = decompose_url(raw_url)
    domain_pat = detect_suspicious_domain_patterns(raw_url)
    shortener = detect_url_shortener(raw_url)
    transport = check_transport_security(raw_url)
    typosquat = detect_typosquatting(raw_url, expected_domain=expected_domain)
    brand_imp = detect_brand_impersonation(
        raw_url,
        declared_company_name=declared_company_name,
        expected_domain=expected_domain,
    )
    redirects = analyze_redirect_risk(raw_url)
    paths = detect_malicious_link_indicators(raw_url)
    sandbox = inspect_url_sandboxed(raw_url, threat_intel=threat_intel)

    lexical_penalty = 20.0 if lex["flags"] else 0.0
    total_penalty = (
        lexical_penalty
        + domain_pat["risk_penalty"]
        + shortener["risk_penalty"]
        + transport["risk_penalty"]
        + typosquat["risk_penalty"]
        + brand_imp["risk_penalty"]
        + redirects["risk_penalty"]
        + paths["risk_penalty"]
        + sandbox["risk_penalty"]
    )
    risk_score = round(min(100.0, max(0.0, total_penalty)), 2)

    all_flags = sorted(
        set(
            lex["flags"]
            + domain_pat["flags"]
            + shortener["flags"]
            + transport["flags"]
            + typosquat["flags"]
            + brand_imp["flags"]
            + redirects["flags"]
            + paths["flags"]
            + sandbox["flags"]
        )
    )

    impersonated = (
        brand_imp["impersonated_brand"]
        or (typosquat["matched_brand_domain"].split(".", 1)[0] if typosquat["typosquat_detected"] else "")
    )
    return {
        "raw_url": raw_url.strip(),
        "normalized_domain": lex["host"],
        "is_https": transport["is_https"],
        "is_shortener": shortener["is_shortener"],
        "impersonated_brand": impersonated,
        "risk_score": risk_score,
        "risk_band": classify_url_risk_band(risk_score),
        "risk_indicators": all_flags,
        "lexical_features": lex,
        "component_breakdown": {
            "domain_patterns": domain_pat,
            "shortener": shortener,
            "transport": transport,
            "typosquatting": typosquat,
            "brand_impersonation": brand_imp,
            "redirects": redirects,
            "phishing_paths": paths,
            "sandbox_inspection": sandbox,
        },
        "disclaimer": URL_RISK_DISCLAIMER,
    }
