"""Unit tests for salary range realism and outlier analyzer."""

from apps.jobs.analyzers.salary_analyzer import analyze_salary


def test_realistic_engineer_salary_has_zero_risk() -> None:
    res = analyze_salary(
        salary_min=110000,
        salary_max=145000,
        currency="USD",
        title="Software Engineer",
        employment_type="FULL_TIME",
    )
    assert res["salary_risk_score"] == 0.0
    assert res["flags"] == []


def test_inverted_range_and_extreme_entry_salary_flagged() -> None:
    res = analyze_salary(
        salary_min=250000,
        salary_max=180000,
        currency="USD",
        title="Remote Data Entry Clerk",
        employment_type="FULL_TIME",
        description="Earn $200/hr typing forms from home.",
    )
    assert "INVERTED_SALARY_RANGE" in res["flags"]
    assert "UNREALISTIC_ENTRY_SALARY" in res["flags"]
    assert "UNREALISTIC_HOURLY_CLAIM" in res["flags"]
    assert res["salary_risk_score"] >= 0.8


def test_inr_currency_normalization_avoids_false_outlier() -> None:
    # 1,200,000 INR ~ $14,400 USD — completely normal in INR
    res = analyze_salary(
        salary_min=900000,
        salary_max=1200000,
        currency="INR",
        title="Junior Data Analyst",
    )
    assert "UNREALISTIC_ENTRY_SALARY" not in res["flags"]
    assert res["salary_risk_score"] == 0.0
