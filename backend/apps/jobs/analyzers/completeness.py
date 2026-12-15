"""Deterministic 0-100 job description completeness scoring rubric."""

from __future__ import annotations

from typing import Any

from apps.jobs.models import EmploymentType, JobPosting


def compute_completeness_score(job: JobPosting) -> dict[str, Any]:
    """Compute a 0-100 completeness score and per-criterion breakdown."""
    breakdown = {
        "title": 10.0 if len((job.title or "").strip()) >= 4 else 0.0,
        "company_name": 15.0 if len((job.company_name or "").strip()) >= 2 else 0.0,
        "company_profile": 10.0 if len((job.company_profile or "").strip()) >= 30 else 0.0,
        "description": 20.0 if len((job.description or "").strip()) >= 80 else (
            10.0 if len((job.description or "").strip()) >= 30 else 0.0
        ),
        "requirements": 15.0 if len((job.requirements or "").strip()) >= 20 else 0.0,
        "salary": 10.0 if (job.salary_min is not None or job.salary_max is not None) else 0.0,
        "location": 10.0 if (bool((job.location or "").strip()) or job.is_remote) else 0.0,
        "employment_type": 5.0 if job.employment_type != EmploymentType.UNKNOWN else 0.0,
        "benefits_or_contact": 5.0 if (
            bool((job.benefits or "").strip())
            or bool((job.contact_email or "").strip())
            or bool((job.application_url or "").strip())
        ) else 0.0,
    }
    total = round(sum(breakdown.values()), 2)
    missing = [field for field, pts in breakdown.items() if pts == 0.0]
    return {
        "completeness_score": total,
        "breakdown": breakdown,
        "missing_fields": missing,
    }
