"""Views for authentication and account management."""

from __future__ import annotations

from django.core import signing
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.models import User
from apps.accounts.serializers import (
    LoginSerializer,
    LogoutSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    ResendVerificationSerializer,
    UserSerializer,
    VerifyEmailSerializer,
)
from apps.accounts.tokens import (
    send_password_reset_email,
    send_verification_email,
    verify_email_verification_token,
    verify_password_reset_token,
)


class RegisterView(APIView):
    """Register a new Job Seeker or Recruiter account."""

    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        send_verification_email(user)
        return Response(
            {
                "user": UserSerializer(user).data,
                "message": "Registration successful. Please verify your email address.",
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """Issue JWT access and rotating refresh tokens."""

    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data
        return Response(
            {
                "access": payload["access"],
                "refresh": payload["refresh"],
                "user": UserSerializer(payload["user"]).data,
            },
            status=status.HTTP_200_OK,
        )


class RotatingTokenRefreshView(TokenRefreshView):
    """Rotate refresh token and blacklist the prior token."""

    permission_classes = [AllowAny]


class LogoutView(APIView):
    """Revoke refresh token on logout."""

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            token.blacklist()
        except TokenError:
            return Response(
                {"detail": "Invalid or already blacklisted refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"message": "Logged out successfully."}, status=status.HTTP_200_OK)


class VerifyEmailView(APIView):
    """Verify a user's email address using a signed verification token."""

    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = verify_email_verification_token(serializer.validated_data["token"])
        except signing.SignatureExpired:
            return Response(
                {"detail": "Verification token has expired."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except signing.BadSignature:
            return Response(
                {"detail": "Invalid verification token."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not user.is_email_verified:
            user.is_email_verified = True
            user.save(update_fields=["is_email_verified", "updated_at"])

        return Response(
            {"message": "Email verified successfully.", "user": UserSerializer(user).data},
            status=status.HTTP_200_OK,
        )


class ResendVerificationView(APIView):
    """Resend verification token without leaking account existence."""

    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        serializer = ResendVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email=email, is_active=True).first()
        if user and not user.is_email_verified:
            send_verification_email(user)
        return Response(
            {"message": "If an unverified account exists for that email, a verification link has been sent."},
            status=status.HTTP_200_OK,
        )


class PasswordResetRequestView(APIView):
    """Initiate password reset flow without leaking account existence."""

    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email=email, is_active=True).first()
        if user:
            send_password_reset_email(user)
        return Response(
            {"message": "If an account exists for that email, a password reset token has been sent."},
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(APIView):
    """Complete password reset using a valid one-time signed token."""

    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = verify_password_reset_token(serializer.validated_data["token"])
        except signing.SignatureExpired:
            return Response({"detail": "Password reset token has expired."}, status=status.HTTP_400_BAD_REQUEST)
        except signing.BadSignature:
            return Response({"detail": "Invalid or already used password reset token."}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password", "updated_at"])
        return Response({"message": "Password has been reset successfully."}, status=status.HTTP_200_OK)
