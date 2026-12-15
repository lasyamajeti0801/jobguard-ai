"""REST API views for job posting submission, listing, and bookmarks."""

from __future__ import annotations

from django.db.models import Q, QuerySet
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import UserRole
from apps.accounts.permissions import IsJobSeeker, IsOwnerOrAnalystOrAdmin
from apps.jobs.models import JobPosting, SavedJob
from apps.jobs.serializers import (
    JobPostingCreateSerializer,
    JobPostingDetailSerializer,
    SavedJobSerializer,
)
from apps.jobs.services import evaluate_job_posting


class JobAnalyzeView(APIView):
    """Submit a single job posting for structural and fraud-indicator evaluation."""

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        serializer = JobPostingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        job = serializer.save(submitted_by=request.user)
        evaluate_job_posting(job)
        return Response(JobPostingDetailSerializer(job).data, status=status.HTTP_201_CREATED)


class JobListView(APIView):
    """List job postings scoped by RBAC (owner for seekers/recruiters; all for analysts/admins)."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        qs: QuerySet[JobPosting] = JobPosting.objects.all()
        if request.user.role not in (UserRole.FRAUD_ANALYST, UserRole.ADMIN):
            qs = qs.filter(submitted_by=request.user)

        query = request.query_params.get("q", "").strip()
        if query:
            qs = qs.filter(
                Q(title__icontains=query)
                | Q(company_name__icontains=query)
                | Q(description__icontains=query)
            )

        return Response(JobPostingDetailSerializer(qs[:100], many=True).data, status=status.HTTP_200_OK)


class JobDetailView(APIView):
    """Retrieve a specific job posting if owned or viewed by an analyst/admin."""

    permission_classes = [IsAuthenticated, IsOwnerOrAnalystOrAdmin]
    owner_field = "submitted_by"

    def get(self, request: Request, job_id: str) -> Response:
        job = get_object_or_404(JobPosting, id=job_id)
        self.check_object_permissions(request, job)
        return Response(JobPostingDetailSerializer(job).data, status=status.HTTP_200_OK)


class SavedJobToggleView(APIView):
    """Bookmark or unbookmark a job posting for Job Seekers."""

    permission_classes = [IsJobSeeker]

    def post(self, request: Request, job_id: str) -> Response:
        job = get_object_or_404(JobPosting, id=job_id)
        notes = str(request.data.get("notes", "")).strip()
        saved, created = SavedJob.objects.update_or_create(
            user=request.user,
            job=job,
            defaults={"notes": notes},
        )
        code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(SavedJobSerializer(saved).data, status=code)

    def delete(self, request: Request, job_id: str) -> Response:
        deleted_count, _ = SavedJob.objects.filter(user=request.user, job_id=job_id).delete()
        if deleted_count == 0:
            return Response({"detail": "Bookmark not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response({"message": "Bookmark removed."}, status=status.HTTP_200_OK)


class SavedJobListView(APIView):
    """List saved job postings for the authenticated Job Seeker."""

    permission_classes = [IsJobSeeker]

    def get(self, request: Request) -> Response:
        saved = SavedJob.objects.filter(user=request.user).select_related("job")
        return Response(SavedJobSerializer(saved, many=True).data, status=status.HTTP_200_OK)
