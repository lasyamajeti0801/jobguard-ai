"""Admin configuration for ModelVersion."""

from django.contrib import admin
from apps.analysis.models import ModelVersion


@admin.register(ModelVersion)
class ModelVersionAdmin(admin.ModelAdmin):
    list_display = ("name", "model_type", "version_tag", "is_active", "trained_at")
    list_filter = ("model_type", "is_active")
    search_fields = ("name", "version_tag")
