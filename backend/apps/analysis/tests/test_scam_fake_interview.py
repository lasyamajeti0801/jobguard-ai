"""Unit tests for fake interview invitation detector (Task #072)."""

from apps.analysis.scam_detectors.fake_interview import detect_fake_interview_scam


def test_fake_interview_vs_legitimate_zoom_teams_scheduling() -> None:
    scam = detect_fake_interview_scam(
        "Instant hire! Complete your text-only interview via Telegram and pay $25 interview slot fee."
    )
    assert scam["detected"] is True
    assert scam["category"] == "FAKE_INTERVIEW"
    assert scam["severity"] == "HIGH"
    assert len(scam["matches"]) >= 2

    legit = detect_fake_interview_scam(
        "Candidates will complete a 45-minute technical interview on Zoom or Microsoft Teams with our engineering panel."
    )
    assert legit["detected"] is False
    assert legit["legitimate_video_cues_present"] is True
    assert legit["score"] == 0.0
