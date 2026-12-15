"""API views for recruiter profiles and verification workflows."""

from __future__ import annotations

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import UserRole
from apps.accounts.permissions import IsAnalystOrAdmin, IsRecruiter
from apps.recruiters.models import (
    RecruiterNotification,
    RecruiterProfile,
    VerificationRequest,
    VerificationStatus,
)
from apps.recruiters.serializers import (
    RecruiterNotificationSerializer,
    RecruiterProfileSerializer,
    RecruiterProfileUpdateSerializer,
    VerificationRequestCreateSerializer,
    VerificationRequestSerializer,
    VerificationReviewSerializer,
)
from apps.recruiters.services.risk_assessment import assess_recruiter_risk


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
        assess_recruiter_risk(updated)
        updated.refresh_from_db()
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


DECISION_TO_STATUS = {
    "APPROVE": VerificationStatus.VERIFIED,
    "FLAG": VerificationStatus.FLAGGED,
    "REJECT": VerificationStatus.REJECTED,
}


class VerificationRequestListCreateView(APIView):
    """Recruiters submit/view own verification requests; Analysts/Admins view all."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        role = getattr(request.user, "role", None)
        qs = VerificationRequest.objects.select_related("recruiter__user", "reviewed_by")
        if role in (UserRole.FRAUD_ANALYST, UserRole.ADMIN):
            items = qs.all()
        elif role == UserRole.RECRUITER:
            profile = get_or_create_recruiter_profile(request.user)
            items = qs.filter(recruiter=profile)
        else:
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        return Response(VerificationRequestSerializer(items, many=True).data)

    def post(self, request: Request) -> Response:
        if getattr(request.user, "role", None) != UserRole.RECRUITER:
            return Response({"detail": "Only recruiters can submit verification requests."}, status=status.HTTP_403_FORBIDDEN)
        profile = get_or_create_recruiter_profile(request.user)
        serializer = VerificationRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        req = VerificationRequest.objects.create(
            recruiter=profile,
            document_path=serializer.validated_data["document_path"].strip(),
            notes=serializer.validated_data.get("notes", "").strip(),
            status=VerificationStatus.PENDING,
        )
        return Response(VerificationRequestSerializer(req).data, status=status.HTTP_201_CREATED)


class VerificationRequestReviewView(APIView):
    """Analyst/Admin adjudication endpoint (APPROVE / FLAG / REJECT) with audit & notification."""

    permission_classes = [IsAnalystOrAdmin]

    def post(self, request: Request, request_id) -> Response:
        ver_req = get_object_or_404(
            VerificationRequest.objects.select_related("recruiter__company"), id=request_id
        )
        serializer = VerificationReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        decision = serializer.validated_data["decision"]
        new_status = DECISION_TO_STATUS[decision]
        comment = serializer.validated_data.get("review_comment", "").strip()

        ver_req.status = new_status
        ver_req.reviewed_by = request.user
        ver_req.review_comment = comment
        ver_req.reviewed_at = timezone.now()
        ver_req.save()

        profile = ver_req.recruiter
        profile.verification_status = new_status
        profile.save(update_fields=["verification_status", "updated_at"])

        if profile.company is not None and new_status == VerificationStatus.VERIFIED:
            profile.company.is_verified = True
            profile.company.save(update_fields=["is_verified"])

        RecruiterNotification.objects.create(
            recruiter=profile,
            title=f"Verification status updated: {new_status}",
            message=comment or f"Your verification request was adjudicated as {new_status}.",
            status_snapshot=new_status,
        )
        return Response(VerificationRequestSerializer(ver_req).data)


class RecruiterNotificationListView(APIView):
    """List verification notifications for the authenticated recruiter."""

    permission_classes = [IsRecruiter]

    def get(self, request: Request) -> Response:
        profile = get_or_create_recruiter_profile(request.user)
        notes = profile.notifications.all()
        return Response(RecruiterNotificationSerializer(notes, many=True).data)


class RecruiterRiskAssessmentView(APIView):
    """Unified recruiter risk score and public verification badge endpoint."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request, recruiter_id) -> Response:
        profile = get_object_or_404(
            RecruiterProfile.objects.select_related("user", "company"),
            id=recruiter_id,
        )
        assessment = assess_recruiter_risk(profile)
        return Response(assessment)
