"""Benchmark and edge-case tests for the unified NLP pipeline."""

import time

from preprocessing.pipeline import NUMERIC_FEATURE_NAMES, extract_nlp_features, extract_numeric_vector


def test_pipeline_edge_cases_and_schema() -> None:
    for empty_val in ("", None, "   \n\t "):
        res = extract_nlp_features(empty_val)
        assert res["nlp_risk_score"] == 0.0
        assert len(extract_numeric_vector(empty_val)) == len(NUMERIC_FEATURE_NAMES)

    unicode_text = "Café\u200b Manager — Earn €5000/week 🚀! Pay registration fee via wire transfer immediately!"
    uni_res = extract_nlp_features(unicode_text)
    assert uni_res["nlp_risk_score"] > 0.3
    assert set(uni_res["numeric_features"].keys()) == set(NUMERIC_FEATURE_NAMES)

    long_jd = "Build reliable Django APIs and PostgreSQL migrations. " * 250
    long_res = extract_nlp_features(long_jd)
    assert long_res["numeric_features"]["char_len"] > 10000


def test_pipeline_latency_under_budget() -> None:
    scam_sample = (
        "URGENT!! Specially selected for guaranteed income! Complete a Telegram interview within 2 hours "
        "and send a refundable registration fee via wire transfer."
    )
    legit_sample = (
        "Northstar Security Labs LLC in Austin, TX seeks a Backend Engineer with Python, Django, "
        "and SQL skills to maintain REST APIs and unit tests."
    )

    t0 = time.perf_counter()
    for _ in range(25):
        s_res = extract_nlp_features(scam_sample)
        l_res = extract_nlp_features(legit_sample)
        assert s_res["nlp_risk_score"] > l_res["nlp_risk_score"]
    elapsed = time.perf_counter() - t0
    assert elapsed < 2.0, f"50 pipeline runs took {elapsed:.3f}s (expected < 2.0s)"
