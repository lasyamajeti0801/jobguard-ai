"""Serializers for job posting submission, retrieval, and bookmarking."""

from __future__ import annotations

from typing import Any

from rest_framework import serializers

from apps.jobs.models import BulkJobBatch, EmploymentType, JobPosting, SavedJob
from apps.jobs.services import RESPONSIBLE_AI_DISCLAIMER


class JobPostingCreateSerializer(serializers.ModelSerializer):
    """Validate manual job posting submission payloads."""

    employment_type = serializers.ChoiceField(
        choices=EmploymentType.choices,
        default=EmploymentType.UNKNOWN,
        required=False,
    )

    class Meta:
        model = JobPosting
        fields = [
            "title",
            "company_name",
            "company_profile",
            "description",
            "requirements",
            "benefits",
            "salary_min",
            "salary_max",
            "salary_currency",
            "employment_type",
            "location",
            "is_remote",
            "contact_email",
            "contact_phone",
            "application_url",
        ]

    def validate_title(self, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise serializers.ValidationError("Job title must be at least 2 characters.")
        return cleaned

    def validate_description(self, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 10:
            raise serializers.ValidationError("Job description must be at least 10 characters.")
        return cleaned


class JobPostingDetailSerializer(serializers.ModelSerializer):
    """Serialize analyzed job posting with completeness, flags, and AI disclaimer."""

    disclaimer = serializers.SerializerMethodField()

    class Meta:
        model = JobPosting
        fields = [
            "id",
            "submitted_by",
            "batch",
            "title",
            "company_name",
            "company_profile",
            "description",
            "requirements",
            "benefits",
            "salary_min",
            "salary_max",
            "salary_currency",
            "employment_type",
            "location",
            "is_remote",
            "contact_email",
            "contact_phone",
            "application_url",
            "completeness_score",
            "consistency_flags",
            "disclaimer",
            "created_at",
        ]
        read_only_fields = fields

    def get_disclaimer(self, obj: JobPosting) -> str:
        return RESPONSIBLE_AI_DISCLAIMER


class SavedJobSerializer(serializers.ModelSerializer):
    """Serialize user's bookmarked job posting."""

    job_detail = JobPostingDetailSerializer(source="job", read_only=True)

    class Meta:
        model = SavedJob
        fields = ["id", "job", "notes", "job_detail", "created_at"]
        read_only_fields = ["id", "job", "job_detail", "created_at"]

    def validate_notes(self, value: Any) -> str:
        return str(value or "").strip()


class BulkJobBatchSerializer(serializers.ModelSerializer):
    """Serialize bulk job posting batch progress and summary."""

    class Meta:
        model = BulkJobBatch
        fields = [
            "id",
            "filename",
            "total_rows",
            "processed_rows",
            "failed_rows",
            "status",
            "error_summary",
            "created_at",
            "completed_at",
        ]
        read_only_fields = fields
