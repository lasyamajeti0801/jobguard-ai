"""API views for recruiter profiles and verification workflows."""

from __future__ import annotations

from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAnalystOrAdmin, IsRecruiter
from apps.recruiters.models import RecruiterProfile
from apps.recruiters.serializers import (
    RecruiterProfileSerializer,
    RecruiterProfileUpdateSerializer,
)


def get_or_create_recruiter_profile(user) -> RecruiterProfile:
    """Ensure a Recruiter user always has a RecruiterProfile record."""
    profile, _ = RecruiterProfile.objects.get_or_create(
        user=user,
        defaults={
            "work_email": user.email,
            "email_domain": user.email.split("@", 1)[1].lower() if "@" in user.email else "",
        },
    )
    return profile


class RecruiterMeView(APIView):
    """Retrieve or update the authenticated recruiter's profile and company details."""

    permission_classes = [IsRecruiter]

    def get(self, request: Request) -> Response:
        profile = get_or_create_recruiter_profile(request.user)
        return Response(RecruiterProfileSerializer(profile).data)

    def patch(self, request: Request) -> Response:
        profile = get_or_create_recruiter_profile(request.user)
        serializer = RecruiterProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = serializer.update_profile(profile, serializer.validated_data)
        return Response(RecruiterProfileSerializer(updated).data)


class DuplicateRecruiterClusterListView(APIView):
    """Surface clustered duplicate/sockpuppet recruiter accounts to Fraud Analysts and Admins."""

    permission_classes = [IsAnalystOrAdmin]

    def get(self, request: Request) -> Response:
        flagged = (
            RecruiterProfile.objects.select_related("user", "company")
            .filter(duplicate_cluster_id__isnull=False)
            .order_by("duplicate_cluster_id", "-updated_at")
        )
        clusters: dict[str, list[dict]] = {}
        for profile in flagged:
            cid = str(profile.duplicate_cluster_id)
            clusters.setdefault(cid, []).append(RecruiterProfileSerializer(profile).data)
        return Response(
            {
                "cluster_count": len(clusters),
                "clusters": [
                    {"duplicate_cluster_id": cid, "profiles": members}
                    for cid, members in clusters.items()
                ],
            }
        )
