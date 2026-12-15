"""App configuration for AI analysis and model registry."""

from django.apps import AppConfig


class AnalysisConfig(AppConfig):
    """Django AppConfig for AI/ML analysis, scoring, XAI, and model registry."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.analysis"
    verbose_name = "AI Analysis & Model Registry"
