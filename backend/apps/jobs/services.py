"""Service layer orchestrating all Module 2 job posting analyzers."""

from __future__ import annotations

from typing import Any

from apps.analysis.scam_detectors.aggregator import classify_scam_typologies
from apps.jobs.analyzers.company_analyzer import analyze_company_info
from apps.jobs.analyzers.completeness import compute_completeness_score
from apps.jobs.analyzers.contact_extractor import extract_contacts_and_keywords
from apps.jobs.analyzers.employment_analyzer import analyze_employment_type
from apps.jobs.analyzers.location_analyzer import analyze_location_consistency
from apps.jobs.analyzers.salary_analyzer import analyze_salary
from apps.jobs.analyzers.title_analyzer import analyze_job_title
from apps.jobs.models import JobPosting
from apps.security_checks.url.scorer import score_url_risk

RESPONSIBLE_AI_DISCLAIMER = (
    "Risk scores and consistency flags are probabilistic indicators for decision support "
    "and do not constitute definitive proof of fraud."
)


def evaluate_job_posting(job: JobPosting) -> JobPosting:
    """Run all structural, consistency, contact, and completeness analyzers on a JobPosting."""
    title_res = analyze_job_title(job.title, job.description)
    company_res = analyze_company_info(job.company_name, job.company_profile, job.contact_email)
    salary_res = analyze_salary(
        job.salary_min,
        job.salary_max,
        job.salary_currency,
        job.title,
        job.employment_type,
        job.description,
    )
    emp_res = analyze_employment_type(job.employment_type, job.title, job.description, job.requirements)
    loc_res = analyze_location_consistency(job.location, job.is_remote, job.description)
    contact_res = extract_contacts_and_keywords(
        "\n".join([job.title, job.description, job.requirements, job.contact_email, job.contact_phone])
    )
    completeness_res = compute_completeness_score(job)
    scam_res = classify_scam_typologies(
        "\n".join([job.description, job.requirements]),
        title=job.title,
        salary_min=float(job.salary_min) if job.salary_min is not None else None,
        salary_max=float(job.salary_max) if job.salary_max is not None else None,
        currency=job.salary_currency,
        employment_type=job.employment_type,
    )
    url_res = (
        score_url_risk(
            raw_url=job.application_url,
            declared_company_name=job.company_name,
        )
        if (job.application_url or "").strip()
        else None
    )

    all_indicators: list[str] = (
        title_res["flags"]
        + company_res["flags"]
        + salary_res["flags"]
        + emp_res["flags"]
        + loc_res["flags"]
        + contact_res["flags"]
        + (url_res["risk_indicators"] if url_res else [])
    )
    structural_risk = round(
        min(
            1.0,
            0.20 * title_res["title_risk_score"]
            + 0.20 * company_res["company_risk_score"]
            + 0.15 * salary_res["salary_risk_score"]
            + 0.15 * emp_res["employment_risk_score"]
            + 0.10 * loc_res["location_risk_score"]
            + 0.20 * contact_res["contact_risk_score"],
        ),
        3,
    )

    flags: dict[str, Any] = {
        "structural_risk_score": structural_risk,
        "indicators": sorted(set(all_indicators)),
        "title": title_res,
        "company": company_res,
        "salary": salary_res,
        "employment": emp_res,
        "location": loc_res,
        "contacts": contact_res,
        "completeness": completeness_res,
        "scam_typology": scam_res,
        "url_check": url_res,
    }
    job.completeness_score = completeness_res["completeness_score"]
    job.consistency_flags = flags
    job.save(update_fields=["completeness_score", "consistency_flags"])
    return job
