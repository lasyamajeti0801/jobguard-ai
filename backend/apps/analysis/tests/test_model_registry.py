"""Tests for ModelVersion DB registration and active-model promotion."""

import pytest

from apps.analysis.models import ModelType, ModelVersion
from apps.analysis.registry import register_model_version


@pytest.mark.django_db
def test_register_and_promote_model_version() -> None:
    v1 = register_model_version(
        name="jobguard_ml_ensemble",
        model_type=ModelType.ML_ENSEMBLE,
        version_tag="v1.0.0",
        artifact_path="ml_models/artifacts/ensemble_v1.joblib",
        metrics={"pr_auc": 0.92, "f1": 0.89},
        activate=True,
    )
    assert v1.is_active is True

    v2 = register_model_version(
        name="jobguard_ml_ensemble",
        model_type=ModelType.ML_ENSEMBLE,
        version_tag="v1.1.0",
        artifact_path="ml_models/artifacts/ensemble_v1_1.joblib",
        metrics={"pr_auc": 0.94, "f1": 0.91},
        activate=True,
    )
    v1.refresh_from_db()
    assert v1.is_active is False
    assert v2.is_active is True
    assert ModelVersion.objects.filter(model_type=ModelType.ML_ENSEMBLE, is_active=True).count() == 1
