"""RBAC permission matrix tests across all 4 user roles."""

from types import SimpleNamespace

import pytest
from rest_framework.permissions import BasePermission
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory
from rest_framework.views import APIView

from apps.accounts.models import User, UserRole
from apps.accounts.permissions import (
    IsAdmin,
    IsAnalystOrAdmin,
    IsFraudAnalyst,
    IsJobSeeker,
    IsOwnerOrAnalystOrAdmin,
    IsRecruiter,
)


def _build_view(perm_cls: type[BasePermission]):
    class ProbeView(APIView):
        permission_classes = [perm_cls]

        def get(self, request):
            return Response({"ok": True})

    return ProbeView.as_view()


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("perm_cls", "allowed_roles"),
    [
        (IsJobSeeker, {UserRole.JOB_SEEKER}),
        (IsRecruiter, {UserRole.RECRUITER}),
        (IsFraudAnalyst, {UserRole.FRAUD_ANALYST}),
        (IsAdmin, {UserRole.ADMIN}),
        (IsAnalystOrAdmin, {UserRole.FRAUD_ANALYST, UserRole.ADMIN}),
    ],
)
def test_role_permission_matrix(perm_cls: type[BasePermission], allowed_roles: set[str]) -> None:
    factory = APIRequestFactory()
    view = _build_view(perm_cls)

    # Unauthenticated user must be rejected (401 with JWT auth configured)
    anon_req = factory.get("/probe/")
    assert view(anon_req).status_code == 401

    for role in UserRole.values:
        user = User.objects.create_user(
            email=f"{role.lower()}_{perm_cls.__name__.lower()}@example.com",
            password="ComplexPass!2026",
            full_name=role,
            role=role,
        )
        req = factory.get("/probe/")
        req.user = user
        from rest_framework.test import force_authenticate

        force_authenticate(req, user=user)
        resp = view(req)
        expected = 200 if role in allowed_roles else 403
        assert resp.status_code == expected


@pytest.mark.django_db
def test_object_owner_or_analyst_or_admin_permission() -> None:
    owner = User.objects.create_user(email="owner@example.com", password="ComplexPass!2026", role=UserRole.JOB_SEEKER)
    other = User.objects.create_user(email="other@example.com", password="ComplexPass!2026", role=UserRole.JOB_SEEKER)
    analyst = User.objects.create_user(
        email="analyst@example.com", password="ComplexPass!2026", role=UserRole.FRAUD_ANALYST
    )
    obj = SimpleNamespace(user=owner)
    perm = IsOwnerOrAnalystOrAdmin()
    view = APIView()
    factory = APIRequestFactory()

    for actor, expected in [(owner, True), (other, False), (analyst, True)]:
        req = factory.get("/")
        req.user = actor
        assert perm.has_object_permission(req, view, obj) is expected
