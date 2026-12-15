"""Database models for AI model registry and versioned evaluation metrics."""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.analysis.risk_bands import ThresholdConfig
from apps.analysis.scoring import DEFAULT_HYBRID_WEIGHTS


class ModelType(models.TextChoices):
    """Supported model families in the model registry."""

    LOGREG = "LOGREG", "Logistic Regression"
    RF = "RF", "Random Forest"
    SVM = "SVM", "Support Vector Machine"
    XGB = "XGB", "XGBoost"
    ML_ENSEMBLE = "ML_ENSEMBLE", "ML Soft-Voting Ensemble"
    DISTILBERT = "DISTILBERT", "DistilBERT"
    BERT = "BERT", "BERT"
    HYBRID = "HYBRID", "Hybrid AI Engine"


class ModelVersion(models.Model):
    """Tracks trained ML/DL model artifacts, validation metrics, and active deployment state."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    model_type = models.CharField(max_length=40, choices=ModelType.choices, db_index=True)
    version_tag = models.CharField(max_length=50)
    artifact_path = models.CharField(max_length=500, blank=True, default="")
    metrics = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=False, db_index=True)
    trained_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "analysis_model_version"
        ordering = ["-trained_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "version_tag"],
                name="uq_model_version_name_tag",
            )
        ]

    def __str__(self) -> str:
        return f"{self.name}:{self.version_tag} ({self.model_type})"


class ScoringConfig(models.Model):
    """Singleton database configuration for risk band thresholds and ensemble weights."""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    threshold_low_max = models.FloatField(default=20.0)
    threshold_moderate_max = models.FloatField(default=40.0)
    threshold_suspicious_max = models.FloatField(default=60.0)
    threshold_high_max = models.FloatField(default=80.0)
    ensemble_weights = models.JSONField(default=dict, blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="scoring_config_updates",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "analysis_scoring_config"

    @classmethod
    def get_solo(cls) -> "ScoringConfig":
        """Return singleton ScoringConfig row, creating defaults if absent."""
        obj, _ = cls.objects.get_or_create(
            id=1,
            defaults={"ensemble_weights": dict(DEFAULT_HYBRID_WEIGHTS)},
        )
        if not obj.ensemble_weights:
            obj.ensemble_weights = dict(DEFAULT_HYBRID_WEIGHTS)
            obj.save(update_fields=["ensemble_weights"])
        return obj

    def to_threshold_config(self) -> ThresholdConfig:
        """Convert DB thresholds to a validated ThresholdConfig instance."""
        return ThresholdConfig(
            low_max=self.threshold_low_max,
            moderate_max=self.threshold_moderate_max,
            suspicious_max=self.threshold_suspicious_max,
            high_max=self.threshold_high_max,
        )

    def __str__(self) -> str:
        return (
            f"ScoringConfig(thresholds={self.threshold_low_max}/"
            f"{self.threshold_moderate_max}/{self.threshold_suspicious_max}/{self.threshold_high_max})"
        )


class AnalysisResult(models.Model):
    """Persisted multi-modal risk assessment and immutable scoring config snapshot."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    job = models.ForeignKey(
        "jobs.JobPosting",
        on_delete=models.CASCADE,
        related_name="analysis_results",
    )
    model_version = models.ForeignKey(
        ModelVersion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="analysis_results",
    )
    nlp_features = models.JSONField(default=dict, blank=True)
    ml_scores = models.JSONField(default=dict, blank=True)
    dl_score = models.FloatField(null=True, blank=True)
    recruiter_risk_score = models.FloatField(null=True, blank=True)
    url_risk_score = models.FloatField(null=True, blank=True)
    final_risk_score = models.FloatField(db_index=True)
    risk_band = models.CharField(max_length=30, db_index=True)
    confidence = models.FloatField(default=0.0)
    uncertainty = models.FloatField(default=1.0)
    scam_categories = models.JSONField(default=list, blank=True)
    config_snapshot = models.JSONField(default=dict, blank=True)
    disclaimer = models.TextField(default="")
    created_at = models.DateTimeField(default=timezone.now, editable=False, db_index=True)

    class Meta:
        db_table = "analysis_result"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["risk_band", "-created_at"], name="idx_analysis_band_created"),
        ]

    def __str__(self) -> str:
        return f"AnalysisResult({self.job_id}, {self.final_risk_score}, {self.risk_band})"


class XAIExplanation(models.Model):
    """Persisted XAI explanation artifacts linked 1:1 to an AnalysisResult."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    analysis = models.OneToOneField(
        AnalysisResult,
        on_delete=models.CASCADE,
        related_name="xai_explanation",
    )
    shap_top_features = models.JSONField(default=list, blank=True)
    lime_token_weights = models.JSONField(default=list, blank=True)
    highlighted_sentences = models.JSONField(default=list, blank=True)
    counterfactuals = models.JSONField(default=list, blank=True)
    human_summary = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "analysis_xai_explanation"

    def __str__(self) -> str:
        return f"XAIExplanation({self.analysis_id})"
