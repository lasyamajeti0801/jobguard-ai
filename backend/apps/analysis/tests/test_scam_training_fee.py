"""Unit tests for training fee and paid software license scam detector (Task #076)."""

from apps.analysis.scam_detectors.training_fee import detect_training_fee_scam


def test_training_fee_scam_separates_employer_funded_training() -> None:
    scam = detect_training_fee_scam(
        "Applicants must pay for software license via vendor portal fee and complete mandatory training fee before onboarding."
    )
    assert scam["detected"] is True
    assert scam["category"] == "TRAINING_FEE_SCAM"
    assert scam["severity"] == "HIGH"

    legit = detect_training_fee_scam(
        "Full-time Analyst with fully paid onboarding training where the company covers all training and certification costs."
    )
    assert legit["detected"] is False
    assert legit["score"] == 0.0
