"""Unit tests for recruitment text sentiment and hype scorer."""

from preprocessing.sentiment import analyze_sentiment


def test_neutral_corporate_jd_has_low_hype() -> None:
    jd = (
        "We are seeking a Staff Backend Engineer to design PostgreSQL schemas, "
        "maintain REST endpoints in Django, and review pull requests with peers."
    )
    res = analyze_sentiment(jd)
    assert res["hype_index"] < 0.2
    assert -1.0 <= res["polarity"] <= 1.0


def test_promotional_hype_pitch_scores_high_hype() -> None:
    pitch = (
        "AMAZING DREAM JOB!! Unlimited income and GUARANTEED INCOME from home!! "
        "Make money fast with easy simple tasks! No experience needed!!"
    )
    res = analyze_sentiment(pitch)
    assert res["hype_index"] >= 0.65
    assert res["subjectivity"] > 0.3
