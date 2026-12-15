"""Database models for AI model registry and versioned evaluation metrics."""

from __future__ import annotations

import uuid

from django.db import models
from django.utils import timezone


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
