"""Unit tests for structured risk factor breakdown builder (Task #085)."""

from apps.analysis.xai.risk_factors import build_risk_factor_breakdown


def test_risk_factor_breakdown_assigns_categories_severities_and_evidence() -> None:
    flags = [
        "ADVANCE_PAYMENT_REQUEST",
        "URGENT_RECRUITMENT",
        "COMPANY_EMAIL_DOMAIN_MISMATCH",
        "IDENTITY_THEFT_ATTEMPT",
        "NON_HTTPS_LINK",
    ]
    evidence = {
        "ADVANCE_PAYMENT_REQUEST": "Pay $150 refundable registration fee via wire transfer.",
        "COMPANY_EMAIL_DOMAIN_MISMATCH": "hr@random-mail.xyz vs microsoft.com",
    }
    factors = build_risk_factor_breakdown(flags, evidence_map=evidence)
    assert len(factors) == 5

    categories = {f["category"] for f in factors}
    assert {"Financial", "Urgency", "Domain", "Identity"}.issubset(categories)

    for f in factors:
        assert f["severity"] in ("LOW", "MEDIUM", "HIGH")
        assert isinstance(f["evidence_snippet"], str) and len(f["evidence_snippet"]) > 0

    assert factors[0]["severity"] == "HIGH"
    adv = next(f for f in factors if f["code"] == "ADVANCE_PAYMENT_REQUEST")
    assert "$150 refundable" in adv["evidence_snippet"]
