"""Views for authentication and account management."""

from __future__ import annotations

from datetime import datetime, timezone as dt_timezone

from django.core import signing
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView

from apps.accounts.models import LoginActivity, User, UserSession
from apps.accounts.serializers import (
    ChangePasswordSerializer,
    LoginActivitySerializer,
    LoginSerializer,
    LogoutSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    ResendVerificationSerializer,
    UserSerializer,
    UserSessionSerializer,
    VerifyEmailSerializer,
)
from apps.accounts.tokens import (
    send_password_reset_email,
    send_verification_email,
    verify_email_verification_token,
    verify_password_reset_token,
)


def _get_client_ip(request: Request) -> str:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded:
        return forwarded.split(",")[0].strip()[:64]
    return (request.META.get("REMOTE_ADDR") or "")[:64]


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
    """Issue JWT access and rotating refresh tokens and record session + login activity."""

    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        ip_address = _get_client_ip(request)
        user_agent = (request.META.get("HTTP_USER_AGENT") or "")[:500]
        raw_email = str(request.data.get("email", "")).strip().lower()

        serializer = LoginSerializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
        except AuthenticationFailed as exc:
            matched_user = User.objects.filter(email=raw_email).first() if raw_email else None
            LoginActivity.objects.create(
                user=matched_user,
                email_attempted=raw_email[:255],
                ip_address=ip_address,
                user_agent=user_agent,
                success=False,
                failure_reason=str(exc.detail)[:100],
            )
            raise

        payload = serializer.validated_data
        user = payload["user"]
        expires_at = datetime.fromtimestamp(payload["exp"], tz=dt_timezone.utc)
        session = UserSession.objects.create(
            user=user,
            jti=payload["jti"],
            ip_address=ip_address,
            user_agent=user_agent,
            expires_at=expires_at,
        )
        LoginActivity.objects.create(
            user=user,
            email_attempted=user.email,
            ip_address=ip_address,
            user_agent=user_agent,
            success=True,
        )
        return Response(
            {
                "access": payload["access"],
                "refresh": payload["refresh"],
                "session_id": str(session.id),
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


class RotatingTokenRefreshView(TokenRefreshView):
    """Rotate refresh token, blacklist prior token, and enforce UserSession revocation."""

    permission_classes = [AllowAny]

    def post(self, request: Request, *args: object, **kwargs: object) -> Response:
        raw_refresh = request.data.get("refresh", "")
        old_jti = None
        if isinstance(raw_refresh, str) and raw_refresh.strip():
            try:
                old_token = RefreshToken(raw_refresh)
                old_jti = str(old_token["jti"])
                session = UserSession.objects.filter(jti=old_jti).first()
                if session and session.revoked_at is not None:
                    return Response(
                        {"detail": "Session has been revoked."},
                        status=status.HTTP_401_UNAUTHORIZED,
                    )
            except TokenError:
                pass

        response = super().post(request, *args, **kwargs)
        if response.status_code == 200 and old_jti and "refresh" in response.data:
            new_token = RefreshToken(response.data["refresh"])
            UserSession.objects.filter(jti=old_jti, revoked_at__isnull=True).update(
                jti=str(new_token["jti"]),
                expires_at=datetime.fromtimestamp(int(new_token["exp"]), tz=dt_timezone.utc),
            )
        return response


class LogoutView(APIView):
    """Revoke refresh token and associated UserSession on logout."""

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            jti = str(token["jti"])
            token.blacklist()
            UserSession.objects.filter(user=request.user, jti=jti, revoked_at__isnull=True).update(
                revoked_at=timezone.now()
            )
        except TokenError:
            return Response(
                {"detail": "Invalid or already blacklisted refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"message": "Logged out successfully."}, status=status.HTTP_200_OK)


class SessionListView(APIView):
    """List active and recent sessions for the authenticated user."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        sessions = UserSession.objects.filter(user=request.user)
        return Response(UserSessionSerializer(sessions, many=True).data, status=status.HTTP_200_OK)


class SessionRevokeView(APIView):
    """Revoke a specific session belonging to the authenticated user."""

    permission_classes = [IsAuthenticated]

    def delete(self, request: Request, session_id: str) -> Response:
        session = UserSession.objects.filter(id=session_id, user=request.user).first()
        if session is None:
            return Response({"detail": "Session not found."}, status=status.HTTP_404_NOT_FOUND)

        if session.revoked_at is None:
            session.revoked_at = timezone.now()
            session.save(update_fields=["revoked_at"])
            outstanding = OutstandingToken.objects.filter(jti=session.jti).first()
            if outstanding:
                BlacklistedToken.objects.get_or_create(token=outstanding)

        return Response({"message": "Session revoked."}, status=status.HTTP_200_OK)


class LoginHistoryListView(APIView):
    """Return login activity history for the authenticated user."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        activities = LoginActivity.objects.filter(user=request.user)[:50]
        return Response(LoginActivitySerializer(activities, many=True).data, status=status.HTTP_200_OK)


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


class MeProfileView(APIView):
    """Retrieve or update the authenticated user's profile and settings."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)

    def patch(self, request: Request) -> Response:
        serializer = ProfileUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)


class ChangePasswordView(APIView):
    """Change authenticated user's password and revoke active sessions."""

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password", "updated_at"])

        # Revoke active sessions and blacklist their refresh tokens
        active_sessions = UserSession.objects.filter(user=user, revoked_at__isnull=True)
        jtis = list(active_sessions.values_list("jti", flat=True))
        active_sessions.update(revoked_at=timezone.now())
        for outstanding in OutstandingToken.objects.filter(jti__in=jtis):
            BlacklistedToken.objects.get_or_create(token=outstanding)

        return Response({"message": "Password changed and active sessions revoked."}, status=status.HTTP_200_OK)
