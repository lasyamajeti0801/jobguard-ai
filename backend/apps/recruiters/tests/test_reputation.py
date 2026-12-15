"""Unit tests for recruiter reputation scoring engine."""

import pytest

from apps.accounts.models import User, UserRole
from apps.jobs.models import JobPosting
from apps.recruiters.models import RecruiterProfile, VerificationStatus
from apps.recruiters.services.reputation import compute_recruiter_reputation


@pytest.mark.django_db
def test_reputation_boosts_clean_verified_and_penalizes_confirmed_fraud() -> None:
    u_good = User.objects.create_user(
        email="good@northstar.io", password="ComplexPass!2026", full_name="Good Recruiter", role=UserRole.RECRUITER
    )
    p_good = RecruiterProfile.objects.create(user=u_good, verification_status=VerificationStatus.VERIFIED)
    JobPosting.objects.create(
        submitted_by=u_good,
        title="Backend Engineer",
        description="Build Django REST APIs and PostgreSQL migrations.",
        completeness_score=90.0,
        consistency_flags={"structural_risk_score": 0.05},
    )
    JobPosting.objects.create(
        submitted_by=u_good,
        title="Frontend Engineer",
        description="Build React TypeScript components and Vitest suites.",
        completeness_score=85.0,
        consistency_flags={"structural_risk_score": 0.08},
    )

    rep_good = compute_recruiter_reputation(p_good, confirmed_fraud_reports=0)
    assert rep_good["reputation_score"] > 75.0
    assert rep_good["history_adjustment"] > 0.0

    rep_penalized = compute_recruiter_reputation(p_good, confirmed_fraud_reports=2)
    assert rep_penalized["reputation_score"] < rep_good["reputation_score"]
    assert rep_penalized["report_penalty"] == 44.0


@pytest.mark.django_db
def test_reputation_penalizes_high_risk_postings_and_flagged_status() -> None:
    u_bad = User.objects.create_user(
        email="bad@mailinator.com", password="ComplexPass!2026", full_name="Bad Recruiter", role=UserRole.RECRUITER
    )
    p_bad = RecruiterProfile.objects.create(user=u_bad, verification_status=VerificationStatus.FLAGGED)
    JobPosting.objects.create(
        submitted_by=u_bad,
        title="Earn $5000 weekly",
        description="Pay $150 registration fee via wire transfer.",
        completeness_score=25.0,
        consistency_flags={"structural_risk_score": 0.85},
    )
    rep_bad = compute_recruiter_reputation(p_bad, confirmed_fraud_reports=1)
    assert rep_bad["reputation_score"] == 0.0
