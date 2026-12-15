"""Serializers for account registration and user profiles."""

from __future__ import annotations

from typing import Any

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from apps.accounts.models import User, UserRole

ALLOWED_PUBLIC_ROLES = {UserRole.JOB_SEEKER, UserRole.RECRUITER}


class UserSerializer(serializers.ModelSerializer):
    """Sanitized representation of a User (never exposes password hash)."""

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "full_name",
            "role",
            "is_email_verified",
            "notification_prefs",
            "security_settings",
            "created_at",
        ]
        read_only_fields = ["id", "email", "role", "is_email_verified", "created_at"]


class RegisterSerializer(serializers.ModelSerializer):
    """Serializer for public user registration (Job Seeker or Recruiter)."""

    password = serializers.CharField(write_only=True, min_length=10, style={"input_type": "password"})
    role = serializers.ChoiceField(choices=UserRole.choices, default=UserRole.JOB_SEEKER)

    class Meta:
        model = User
        fields = ["id", "email", "full_name", "role", "password"]
        read_only_fields = ["id"]

    def validate_email(self, value: str) -> str:
        normalized = value.strip().lower()
        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return normalized

    def validate_role(self, value: str) -> str:
        if value not in ALLOWED_PUBLIC_ROLES:
            raise serializers.ValidationError(
                "Public registration is restricted to JOB_SEEKER and RECRUITER roles."
            )
        return value

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    def create(self, validated_data: dict[str, Any]) -> User:
        return User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            full_name=validated_data["full_name"],
            role=validated_data.get("role", UserRole.JOB_SEEKER),
        )
