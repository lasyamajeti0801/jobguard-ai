"""Unit tests for employment type consistency validator."""

from apps.jobs.analyzers.employment_analyzer import analyze_employment_type


def test_consistent_full_time_posting_has_zero_risk() -> None:
    res = analyze_employment_type(
        employment_type="FULL_TIME",
        title="Software Developer",
        description="Full-time salaried engineering role with health benefits and 401k.",
    )
    assert res["employment_risk_score"] == 0.0
    assert res["flags"] == []


def test_full_time_with_upfront_fee_and_unpaid_trial_flagged() -> None:
    res = analyze_employment_type(
        employment_type="FULL_TIME",
        title="Account Representative",
        description="100% commission only after a 2-week unpaid trial and $95 registration fee.",
    )
    assert "FULL_TIME_COMMISSION_ONLY_CONTRADICTION" in res["flags"]
    assert "UNPAID_TRIAL_DEMAND" in res["flags"]
    assert "PRE_EMPLOYMENT_FEE_CLAUSE" in res["flags"]
    assert res["employment_risk_score"] >= 0.9
