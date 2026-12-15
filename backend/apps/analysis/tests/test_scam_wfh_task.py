"""Unit tests for WFH, package reshipping, and task scam detector (Task #074)."""

from apps.analysis.scam_detectors.wfh_task_scam import detect_wfh_task_scam


def test_wfh_reshipping_and_task_scams_flagged_without_penalizing_remote_dev() -> None:
    reship = detect_wfh_task_scam(
        "Work from home! Receive and forward parcels or do package reshipping for easy daily pay."
    )
    assert reship["detected"] is True
    assert reship["category"] == "WFH_TASK_RESHIP_SCAM"

    task = detect_wfh_task_scam(
        "Boost merchant orders and recharge USDT for commissions, or rate apps for cash."
    )
    assert task["detected"] is True
    assert task["severity"] == "HIGH"

    remote_swe = detect_wfh_task_scam(
        "Remote Senior Python Engineer building distributed Django APIs, CI/CD pipelines, and React dashboards."
    )
    assert remote_swe["detected"] is False
    assert remote_swe["score"] == 0.0
