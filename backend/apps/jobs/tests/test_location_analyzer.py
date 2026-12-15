"""Unit tests for location and remote consistency checker."""

from apps.jobs.analyzers.location_analyzer import analyze_location_consistency


def test_consistent_remote_and_onsite_postings_pass() -> None:
    remote_res = analyze_location_consistency("Remote (US)", True, "Collaborate remotely with our distributed team.")
    onsite_res = analyze_location_consistency("Austin, TX", False, "On-site attendance required 5 days a week.")
    assert remote_res["location_risk_score"] == 0.0
    assert onsite_res["location_risk_score"] == 0.0


def test_onsite_city_with_work_from_anywhere_whatsapp_contradiction_flagged() -> None:
    res = analyze_location_consistency(
        location="New York, NY",
        is_remote=False,
        description="Work from anywhere worldwide via WhatsApp! Pay $200 visa processing fee.",
    )
    assert "ONSITE_LOCATION_REMOTE_BODY_CONTRADICTION" in res["flags"]
    assert "VISA_PROCESSING_FEE_BAIT" in res["flags"]
    assert res["location_risk_score"] >= 0.75
