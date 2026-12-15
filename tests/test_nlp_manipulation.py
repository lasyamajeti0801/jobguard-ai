"""Unit tests for manipulative and coercive language detector."""

from preprocessing.manipulation import detect_manipulative_language


def test_detects_manipulation_categories() -> None:
    text = (
        "Congratulations, you were specially selected and pre-approved without interview! "
        "Enjoy guaranteed income overnight. Keep this confidential and message only on Telegram. "
        "Failure to pay forfeits your slot."
    )
    res = detect_manipulative_language(text)
    assert res["manipulation_score"] >= 0.9
    assert "GUARANTEED_INCOME_PROMISE" in res["categories"]
    assert "SECRECY_OFF_PLATFORM" in res["categories"]
    assert "FLATTERY_FAST_SELECTION" in res["categories"]
    assert "AUTHORITY_COERCION" in res["categories"]


def test_benign_fast_hiring_language_does_not_false_positive() -> None:
    benign = (
        "Join our fast-growing engineering team! We offer competitive compensation, "
        "a streamlined 2-stage technical interview, and prompt hiring decisions."
    )
    res = detect_manipulative_language(benign)
    assert res["manipulation_score"] == 0.0
    assert res["categories"] == []
