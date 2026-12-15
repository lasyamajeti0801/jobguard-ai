"""Unit tests for job title anomaly and clickbait analyzer."""

from apps.jobs.analyzers.title_analyzer import analyze_job_title


def test_clean_engineering_title_has_zero_risk() -> None:
    result = analyze_job_title(
        "Senior Backend Engineer",
        "Build resilient Python microservices with 5+ years of production experience.",
    )
    assert result["title_risk_score"] == 0.0
    assert result["flags"] == []


def test_clickbait_income_title_is_flagged() -> None:
    result = analyze_job_title(
        "URGENT HIRING!! EARN $5000/WEEK NO EXPERIENCE!!!",
        "Work from your phone today.",
    )
    assert result["title_risk_score"] >= 0.7
    assert "TITLE_INCOME_CLAIM" in result["flags"]
    assert "TITLE_CLICKBAIT_PHRASE" in result["flags"]
    assert "EXCESSIVE_PUNCTUATION" in result["flags"]
    assert "EXCESSIVE_UPPERCASE" in result["flags"]


def test_senior_title_with_no_experience_body_flagged() -> None:
    result = analyze_job_title(
        "Senior Financial Director",
        "No skills required! Anyone can do this simple task from home.",
    )
    assert "TITLE_SENIORITY_BODY_MISMATCH" in result["flags"]
    assert result["title_risk_score"] >= 0.3
