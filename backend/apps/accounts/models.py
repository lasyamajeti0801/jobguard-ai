"""Custom User model and role definitions for JobGuard AI."""

from __future__ import annotations

import uuid
from typing import Any

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone


class UserRole(models.TextChoices):
    """Role-based access control personas."""

    JOB_SEEKER = "JOB_SEEKER", "Job Seeker"
    RECRUITER = "RECRUITER", "Recruiter"
    FRAUD_ANALYST = "FRAUD_ANALYST", "Fraud Analyst"
    ADMIN = "ADMIN", "Administrator"


class UserManager(BaseUserManager["User"]):
    """Custom manager using normalized email as the unique login identifier."""

    def create_user(
        self,
        email: str,
        password: str | None = None,
        full_name: str = "",
        role: str = UserRole.JOB_SEEKER,
        **extra_fields: Any,
    ) -> "User":
        if not email:
            raise ValueError("An email address is required.")
        if role not in UserRole.values:
            raise ValueError(f"Invalid role '{role}'. Must be one of {list(UserRole.values)}.")

        normalized_email = self.normalize_email(email).strip().lower()
        user = self.model(
            email=normalized_email,
            full_name=full_name.strip(),
            role=role,
            **extra_fields,
        )
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(
        self,
        email: str,
        password: str | None = None,
        full_name: str = "Platform Administrator",
        **extra_fields: Any,
    ) -> "User":
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_email_verified", True)
        extra_fields["role"] = UserRole.ADMIN

        if not extra_fields.get("is_staff"):
            raise ValueError("Superuser must have is_staff=True.")
        if not extra_fields.get("is_superuser"):
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(
            email=email,
            password=password,
            full_name=full_name,
            **extra_fields,
        )


class User(AbstractBaseUser, PermissionsMixin):
    """Primary user entity supporting RBAC and security preferences."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(max_length=255, unique=True, db_index=True)
    full_name = models.CharField(max_length=150)
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.JOB_SEEKER,
        db_index=True,
    )
    is_email_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    notification_prefs = models.JSONField(default=dict, blank=True)
    security_settings = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        db_table = "accounts_user"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.email} ({self.role})"


class UserSession(models.Model):
    """Tracks active and revoked JWT refresh sessions per user."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sessions")
    jti = models.CharField(max_length=255, unique=True, db_index=True)
    ip_address = models.CharField(max_length=64, blank=True, default="")
    user_agent = models.TextField(blank=True, default="")
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "accounts_user_session"
        ordering = ["-created_at"]

    @property
    def is_active(self) -> bool:
        return self.revoked_at is None and self.expires_at > timezone.now()

    def __str__(self) -> str:
        status_label = "active" if self.is_active else "revoked/expired"
        return f"Session({self.user.email}, {status_label})"


class LoginActivity(models.Model):
    """Audit record of successful and failed login attempts."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="login_activities",
    )
    email_attempted = models.EmailField(max_length=255, db_index=True)
    ip_address = models.CharField(max_length=64, blank=True, default="")
    user_agent = models.TextField(blank=True, default="")
    success = models.BooleanField(default=False, db_index=True)
    failure_reason = models.CharField(max_length=100, blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now, editable=False, db_index=True)

    class Meta:
        db_table = "accounts_login_activity"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        outcome = "SUCCESS" if self.success else f"FAILED ({self.failure_reason})"
        return f"LoginActivity({self.email_attempted}: {outcome})"
