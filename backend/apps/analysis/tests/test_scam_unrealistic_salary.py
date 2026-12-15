"""Unit tests for unrealistic salary and get-rich-quick scam detector (Task #073)."""

from apps.analysis.scam_detectors.unrealistic_salary import detect_unrealistic_salary_scam


def test_unrealistic_salary_trips_category_label_and_spares_market_rates() -> None:
    scam = detect_unrealistic_salary_scam(
        "No experience needed! Earn $500/day with guaranteed weekly income working 1 hour.",
        title="Data Entry Clerk",
        salary_min=350000,
        salary_max=500000,
        employment_type="PART_TIME",
    )
    assert scam["detected"] is True
    assert scam["category"] == "UNREALISTIC_SALARY"
    assert scam["severity"] == "HIGH"
    assert len(scam["matches"]) >= 2

    legit = detect_unrealistic_salary_scam(
        "Build and maintain Python backend APIs and PostgreSQL data models.",
        title="Senior Software Engineer",
        salary_min=135000,
        salary_max=165000,
        employment_type="FULL_TIME",
    )
    assert legit["detected"] is False
    assert legit["score"] == 0.0
