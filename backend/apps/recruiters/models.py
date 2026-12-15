"""Database models for companies, recruiter profiles, and verification requests."""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class VerificationStatus(models.TextChoices):
    """Lifecycle verification states for recruiter accounts."""

    PENDING = "PENDING", "Pending Review"
    VERIFIED = "VERIFIED", "Verified"
    FLAGGED = "FLAGGED", "Flagged"
    REJECTED = "REJECTED", "Rejected"


class Company(models.Model):
    """Employer organization linked to one or more recruiter profiles."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, db_index=True)
    website_url = models.CharField(max_length=500, blank=True, default="")
    official_domain = models.CharField(max_length=255, blank=True, default="", db_index=True)
    industry = models.CharField(max_length=120, blank=True, default="")
    registration_number = models.CharField(max_length=100, blank=True, default="")
    bio = models.TextField(blank=True, default="")
    is_verified = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "recruiters_company"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.name


class RecruiterProfile(models.Model):
    """Extended verification, domain, and reputation metadata for recruiter users."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recruiter_profile",
    )
    company = models.ForeignKey(
        Company,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recruiters",
    )
    work_email = models.CharField(max_length=255, blank=True, default="")
    email_domain = models.CharField(max_length=255, blank=True, default="", db_index=True)
    is_disposable_email = models.BooleanField(default=False)
    domain_matches_company = models.BooleanField(default=False)
    phone_number = models.CharField(max_length=40, blank=True, default="")
    linkedin_url = models.CharField(max_length=500, blank=True, default="")
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
        db_index=True,
    )
    reputation_score = models.FloatField(default=50.0)
    risk_score = models.FloatField(default=50.0)
    risk_indicators = models.JSONField(default=dict, blank=True)
    duplicate_cluster_id = models.UUIDField(null=True, blank=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "recruiters_profile"
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return f"RecruiterProfile({self.user_id}, {self.verification_status})"


class VerificationRequest(models.Model):
    """Submitted verification documentation and analyst adjudication record."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recruiter = models.ForeignKey(
        RecruiterProfile,
        on_delete=models.CASCADE,
        related_name="verification_requests",
    )
    document_path = models.CharField(max_length=500, blank=True, default="")
    notes = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
        db_index=True,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_verifications",
    )
    review_comment = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "recruiters_verification_request"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"VerificationRequest({self.recruiter_id}, {self.status})"


class RecruiterNotification(models.Model):
    """Notification generated when a recruiter's verification state changes."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recruiter = models.ForeignKey(
        RecruiterProfile,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    title = models.CharField(max_length=200)
    message = models.TextField()
    status_snapshot = models.CharField(max_length=20, choices=VerificationStatus.choices)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "recruiters_notification"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"RecruiterNotification({self.recruiter_id}, {self.status_snapshot})"
