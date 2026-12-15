"""Service layer for analyzing submitted job postings."""

from __future__ import annotations

from typing import Any

from apps.jobs.models import JobPosting

RESPONSIBLE_AI_DISCLAIMER = (
    "Risk scores and consistency flags are probabilistic indicators for decision support "
    "and do not constitute definitive proof of fraud."
)


def evaluate_job_posting(job: JobPosting) -> JobPosting:
    """Run available job posting analyzers and persist completeness & consistency flags."""
    flags: dict[str, Any] = {
        "has_company_name": bool(job.company_name.strip()),
        "has_salary_range": job.salary_min is not None or job.salary_max is not None,
        "has_location": bool(job.location.strip()) or job.is_remote,
        "indicators": [],
    }
    present_fields = sum(
        1
        for val in [
            job.title.strip(),
            job.company_name.strip(),
            job.description.strip(),
            job.requirements.strip(),
            job.location.strip() or ("Remote" if job.is_remote else ""),
            job.salary_min or job.salary_max,
        ]
        if val
    )
    job.completeness_score = round((present_fields / 6.0) * 100.0, 2)
    job.consistency_flags = flags
    job.save(update_fields=["completeness_score", "consistency_flags"])
    return job
