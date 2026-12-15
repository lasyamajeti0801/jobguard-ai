"""Role-based access control (RBAC) permission classes for JobGuard AI."""

from __future__ import annotations

from typing import Any

from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.accounts.models import UserRole


class HasAnyRole(BasePermission):
    """Base permission checking authenticated user membership in allowed_roles."""

    allowed_roles: tuple[str, ...] = ()

    def has_permission(self, request: Request, view: APIView) -> bool:
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        return getattr(user, "role", None) in self.allowed_roles


class IsJobSeeker(HasAnyRole):
    """Permit access only to Job Seeker accounts."""

    allowed_roles = (UserRole.JOB_SEEKER,)


class IsRecruiter(HasAnyRole):
    """Permit access only to Recruiter accounts."""

    allowed_roles = (UserRole.RECRUITER,)


class IsFraudAnalyst(HasAnyRole):
    """Permit access only to Fraud Analyst accounts."""

    allowed_roles = (UserRole.FRAUD_ANALYST,)


class IsAdmin(HasAnyRole):
    """Permit access only to Administrator accounts."""

    allowed_roles = (UserRole.ADMIN,)


class IsAnalystOrAdmin(HasAnyRole):
    """Permit access to Fraud Analysts and Administrators."""

    allowed_roles = (UserRole.FRAUD_ANALYST, UserRole.ADMIN)


class IsOwnerOrAnalystOrAdmin(BasePermission):
    """Object-level permission allowing resource owner, Fraud Analyst, or Admin."""

    owner_field = "user"

    def has_permission(self, request: Request, view: APIView) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and user.is_active)

    def has_object_permission(self, request: Request, view: APIView, obj: Any) -> bool:
        user = request.user
        if getattr(user, "role", None) in (UserRole.FRAUD_ANALYST, UserRole.ADMIN):
            return True
        owner_attr = getattr(view, "owner_field", self.owner_field)
        owner = getattr(obj, owner_attr, None)
        return owner == user
