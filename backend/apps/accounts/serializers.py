"""Serializers for account registration, JWT authentication, and user profiles."""

from __future__ import annotations

from typing import Any

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import LoginActivity, User, UserRole, UserSession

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


class LoginSerializer(serializers.Serializer):
    """Authenticate email + password and issue rotating JWT pair."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        email = attrs["email"].strip().lower()
        password = attrs["password"]
        user = authenticate(username=email, password=password)
        if user is None:
            raise AuthenticationFailed("Invalid email or password.")
        if not user.is_active:
            raise AuthenticationFailed("User account is disabled.")

        refresh = RefreshToken.for_user(user)
        refresh["role"] = user.role
        return {
            "user": user,
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "jti": str(refresh["jti"]),
            "exp": int(refresh["exp"]),
        }


class LogoutSerializer(serializers.Serializer):
    """Blacklist the provided refresh token on logout."""

    refresh = serializers.CharField()

    def validate_refresh(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError("Refresh token is required.")
        return value


class VerifyEmailSerializer(serializers.Serializer):
    """Validate email verification token submission."""

    token = serializers.CharField()


class ResendVerificationSerializer(serializers.Serializer):
    """Accept email address to resend verification email."""

    email = serializers.EmailField()


class PasswordResetRequestSerializer(serializers.Serializer):
    """Accept email address to initiate password reset."""

    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Validate password reset token and new password."""

    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, min_length=10, style={"input_type": "password"})

    def validate_new_password(self, value: str) -> str:
        validate_password(value)
        return value


class UserSessionSerializer(serializers.ModelSerializer):
    """Expose user session metadata without sensitive token secrets."""

    is_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = UserSession
        fields = [
            "id",
            "ip_address",
            "user_agent",
            "expires_at",
            "revoked_at",
            "is_active",
            "created_at",
        ]
        read_only_fields = fields


class ProfileUpdateSerializer(serializers.ModelSerializer):
    """Allow updating user profile and preferences while locking role and email."""

    class Meta:
        model = User
        fields = ["full_name", "notification_prefs", "security_settings"]

    def validate_notification_prefs(self, value: Any) -> dict[str, Any]:
        if not isinstance(value, dict):
            raise serializers.ValidationError("notification_prefs must be a JSON object.")
        return value

    def validate_security_settings(self, value: Any) -> dict[str, Any]:
        if not isinstance(value, dict):
            raise serializers.ValidationError("security_settings must be a JSON object.")
        return value


class ChangePasswordSerializer(serializers.Serializer):
    """Require current password before updating to a validated new password."""

    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, min_length=10, style={"input_type": "password"})

    def validate_current_password(self, value: str) -> str:
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate_new_password(self, value: str) -> str:
        validate_password(value, user=self.context["request"].user)
        return value


class LoginActivitySerializer(serializers.ModelSerializer):
    """Expose login activity audit records to the owning user."""

    class Meta:
        model = LoginActivity
        fields = [
            "id",
            "email_attempted",
            "ip_address",
            "user_agent",
            "success",
            "failure_reason",
            "created_at",
        ]
        read_only_fields = fields


class ProfileUpdateSerializer(serializers.ModelSerializer):
    """Allow updating user profile and preferences while locking role and email."""

    class Meta:
        model = User
        fields = ["full_name", "notification_prefs", "security_settings"]

    def validate_notification_prefs(self, value: Any) -> dict[str, Any]:
        if not isinstance(value, dict):
            raise serializers.ValidationError("notification_prefs must be a JSON object.")
        return value

    def validate_security_settings(self, value: Any) -> dict[str, Any]:
        if not isinstance(value, dict):
            raise serializers.ValidationError("security_settings must be a JSON object.")
        return value


class ChangePasswordSerializer(serializers.Serializer):
    """Require current password before updating to a validated new password."""

    current_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, min_length=10, style={"input_type": "password"})

    def validate_current_password(self, value: str) -> str:
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate_new_password(self, value: str) -> str:
        validate_password(value, user=self.context["request"].user)
        return value
