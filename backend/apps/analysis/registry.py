"""Model registry helper functions for registering and promoting validated models."""

from __future__ import annotations

from typing import Any

from django.db import transaction

from apps.analysis.models import ModelVersion


@transaction.atomic
def register_model_version(
    *,
    name: str,
    model_type: str,
    version_tag: str,
    artifact_path: str = "",
    metrics: dict[str, Any] | None = None,
    activate: bool = False,
) -> ModelVersion:
    """Register or update a model version and optionally promote it as active for its model_type."""
    if activate:
        ModelVersion.objects.filter(model_type=model_type, is_active=True).update(is_active=False)

    obj, _created = ModelVersion.objects.update_or_create(
        name=name,
        version_tag=version_tag,
        defaults={
            "model_type": model_type,
            "artifact_path": artifact_path,
            "metrics": metrics or {},
            "is_active": activate,
        },
    )
    return obj
