"""Unit tests for fake offer letter linguistic cue detector (Task #079)."""

from apps.analysis.scam_detectors.fake_offer_letter import detect_fake_offer_letter_cues


def test_fake_offer_letter_cues_detected() -> None:
    fake = detect_fake_offer_letter_cues(
        "Dear Valued Candidate, [Insert Company] offer valid for only 24 hours. "
        "Sign and pay within 24 hours. Reply to HR Manager at hr.desk@gmail.com."
    )
    assert fake["detected"] is True
    assert fake["category"] == "FAKE_OFFER_LETTER"
    assert fake["severity"] == "HIGH"
    assert len(fake["matches"]) >= 3

    legit = detect_fake_offer_letter_cues(
        "Dear Priya Sharma, Northstar Labs Inc. is pleased to offer you Software Engineer II. "
        "Please review through our Greenhouse portal by Friday."
    )
    assert legit["detected"] is False
    assert legit["score"] == 0.0
