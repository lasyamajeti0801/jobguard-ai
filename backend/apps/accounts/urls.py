"""URL routing for authentication and account endpoints."""

from django.urls import path

from apps.accounts.views import (
    ChangePasswordView,
    LoginHistoryListView,
    LoginView,
    LogoutView,
    MeProfileView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    RegisterView,
    ResendVerificationView,
    RotatingTokenRefreshView,
    SessionListView,
    SessionRevokeView,
    VerifyEmailView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("token/refresh/", RotatingTokenRefreshView.as_view(), name="auth-token-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("verify-email/", VerifyEmailView.as_view(), name="auth-verify-email"),
    path("resend-verification/", ResendVerificationView.as_view(), name="auth-resend-verification"),
    path("password-reset/", PasswordResetRequestView.as_view(), name="auth-password-reset"),
    path("password-reset/confirm/", PasswordResetConfirmView.as_view(), name="auth-password-reset-confirm"),
    path("sessions/", SessionListView.as_view(), name="auth-session-list"),
    path("sessions/<uuid:session_id>/", SessionRevokeView.as_view(), name="auth-session-revoke"),
    path("login-history/", LoginHistoryListView.as_view(), name="auth-login-history"),
    path("me/", MeProfileView.as_view(), name="auth-me"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
]
