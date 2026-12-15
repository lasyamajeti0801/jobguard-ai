"""Unit tests for custom User model and UserRole enum."""

import pytest
from django.db import IntegrityError

from apps.accounts.models import User, UserRole


@pytest.mark.django_db
def test_create_user_normalizes_email_and_defaults_role() -> None:
    user = User.objects.create_user(
        email="Seeker@Example.COM",
        password="StrongPassword!123",
        full_name="Alex Mercer",
    )
    assert user.email == "seeker@example.com"
    assert user.role == UserRole.JOB_SEEKER
    assert user.is_email_verified is False
    assert user.check_password("StrongPassword!123")


@pytest.mark.django_db
def test_create_user_rejects_invalid_role() -> None:
    with pytest.raises(ValueError, match="Invalid role"):
        User.objects.create_user(
            email="badrole@example.com",
            password="StrongPassword!123",
            full_name="Bad Role",
            role="SUPER_HACKER",
        )


@pytest.mark.django_db
def test_create_user_enforces_unique_email() -> None:
    User.objects.create_user(
        email="dup@example.com",
        password="StrongPassword!123",
        full_name="First User",
    )
    with pytest.raises(IntegrityError):
        User.objects.create_user(
            email="DUP@example.com",
            password="StrongPassword!123",
            full_name="Second User",
        )


@pytest.mark.django_db
def test_create_superuser_assigns_admin_role() -> None:
    admin = User.objects.create_superuser(
        email="admin@jobguard.local",
        password="AdminPassword!123",
    )
    assert admin.role == UserRole.ADMIN
    assert admin.is_staff is True
    assert admin.is_superuser is True
    assert admin.is_email_verified is True
