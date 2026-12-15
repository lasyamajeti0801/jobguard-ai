"""App configuration for job posting ingestion and analysis."""

from django.apps import AppConfig


class JobsConfig(AppConfig):
    """Django AppConfig for job postings and bulk analysis batches."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.jobs"
    verbose_name = "Job Postings & Ingestion"
