"""Tests verifying immutable score audit snapshots across config changes (Task #097)."""

import pytest

from apps.accounts.models import User, UserRole
from apps.analysis.models import ModelType, ModelVersion, ScoringConfig
from apps.analysis.snapshots import create_analysis_snapshot, reproduce_band_from_snapshot
from apps.jobs.models import JobPosting


@pytest.mark.django_db
def test_historical_snapshot_remains_reproducible_after_threshold_updates() -> None:
    user = User.objects.create_user(
        email="snap@example.com", password="ComplexPass!2026", full_name="Snap", role=UserRole.JOB_SEEKER
    )
    job = JobPosting.objects.create(
        submitted_by=user,
        title="Backend Developer",
        description="Build REST APIs.",
    )
    mv = ModelVersion.objects.create(
        name="hybrid-core",
        model_type=ModelType.HYBRID,
        version_tag="v1.0.0",
        is_active=True,
    )

    cfg = ScoringConfig.get_solo()
    analysis = create_analysis_snapshot(
        job=job,
        component_probs={
            "nlp_heuristic": 0.55,
            "ml_ensemble": 0.55,
            "bert_contextual": None,
            "recruiter_risk": None,
            "url_phishing": 0.55,
        },
        model_version=mv,
        scoring_config=cfg,
    )
    assert analysis.final_risk_score == 55.0
    assert analysis.risk_band == "SUSPICIOUS"
    assert analysis.config_snapshot["model_version_tag"] == "v1.0.0"

    # Admin later shifts thresholds drastically
    cfg.threshold_low_max = 10.0
    cfg.threshold_moderate_max = 25.0
    cfg.threshold_suspicious_max = 45.0
    cfg.threshold_high_max = 70.0
    cfg.save()

    analysis.refresh_from_db()
    assert analysis.risk_band == "SUSPICIOUS"
    assert reproduce_band_from_snapshot(analysis) == "SUSPICIOUS"
