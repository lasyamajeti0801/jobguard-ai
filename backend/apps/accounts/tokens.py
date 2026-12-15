"""Signed token helpers and email notification dispatchers for accounts."""

from __future__ import annotations

import hashlib

from django.conf import settings
from django.core import signing
from django.core.mail import send_mail

from apps.accounts.models import User

EMAIL_VERIFY_SALT = "jobguard.accounts.email-verify"
PASSWORD_RESET_SALT = "jobguard.accounts.password-reset"


def generate_email_verification_token(user: User) -> str:
    """Create a signed, time-stamped email verification token bound to user ID and email."""
    payload = {"user_id": str(user.id), "email": user.email}
    return signing.dumps(payload, salt=EMAIL_VERIFY_SALT)


def verify_email_verification_token(token: str, max_age_seconds: int = 86400) -> User:
    """Validate signed token and return the matching User, raising BadSignature/SignatureExpired."""
    data = signing.loads(token, salt=EMAIL_VERIFY_SALT, max_age=max_age_seconds)
    user = User.objects.filter(id=data.get("user_id"), email=data.get("email")).first()
    if user is None:
        raise signing.BadSignature("User no longer matches verification token.")
    return user


def send_verification_email(user: User) -> str:
    """Generate a verification token and dispatch an email via configured Django backend."""
    token = generate_email_verification_token(user)
    send_mail(
        subject="Verify your JobGuard AI account",
        message=(
            f"Hello {user.full_name or user.email},\n\n"
            f"Use the verification token below to verify your JobGuard AI email address:\n\n"
            f"{token}\n\n"
            f"This token expires in 24 hours."
        ),
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@jobguard.local"),
        recipient_list=[user.email],
        fail_silently=False,
    )
    return token


def _password_fingerprint(user: User) -> str:
    return hashlib.sha256(user.password.encode("utf-8")).hexdigest()[:16]


def generate_password_reset_token(user: User) -> str:
    """Create a one-time signed password reset token bound to current password hash."""
    payload = {
        "user_id": str(user.id),
        "email": user.email,
        "fp": _password_fingerprint(user),
    }
    return signing.dumps(payload, salt=PASSWORD_RESET_SALT)


def verify_password_reset_token(token: str, max_age_seconds: int = 3600) -> User:
    """Validate password reset token and verify password hash has not changed since issuance."""
    data = signing.loads(token, salt=PASSWORD_RESET_SALT, max_age=max_age_seconds)
    user = User.objects.filter(id=data.get("user_id"), email=data.get("email"), is_active=True).first()
    if user is None or _password_fingerprint(user) != data.get("fp"):
        raise signing.BadSignature("Invalid or already used password reset token.")
    return user


def send_password_reset_email(user: User) -> str:
    """Generate a password reset token and dispatch email."""
    token = generate_password_reset_token(user)
    send_mail(
        subject="Reset your JobGuard AI password",
        message=(
            f"Hello {user.full_name or user.email},\n\n"
            f"Use the token below to reset your password:\n\n"
            f"{token}\n\n"
            f"This token expires in 1 hour."
        ),
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@jobguard.local"),
        recipient_list=[user.email],
        fail_silently=False,
    )
    return token
