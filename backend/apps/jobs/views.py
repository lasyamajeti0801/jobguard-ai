"""REST API views for job posting submission, listing, and bookmarks."""

from __future__ import annotations

import csv
import io
from typing import Any

from django.db.models import Q, QuerySet
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import UserRole
from apps.accounts.permissions import IsJobSeeker, IsOwnerOrAnalystOrAdmin
from apps.analysis.xai.report_export import (
    PDFBinaryRenderer,
    build_xai_explanation_bundle,
    render_xai_pdf_bytes,
)
from apps.jobs.models import BulkJobBatch, JobPosting, SavedJob
from apps.jobs.serializers import (
    BulkJobBatchSerializer,
    JobPostingCreateSerializer,
    JobPostingDetailSerializer,
    SavedJobSerializer,
)
from apps.jobs.services import evaluate_job_posting
from apps.jobs.tasks import dispatch_bulk_batch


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


class JobXAIReportView(APIView):
    """Downloadable XAI explanation report in JSON or PDF format."""

    permission_classes = [IsAuthenticated, IsOwnerOrAnalystOrAdmin]
    owner_field = "submitted_by"
    renderer_classes = [JSONRenderer, PDFBinaryRenderer]

    def get(self, request: Request, job_id: str) -> Response | HttpResponse:
        job = get_object_or_404(JobPosting, id=job_id)
        self.check_object_permissions(request, job)
        bundle = build_xai_explanation_bundle(job)
        export_fmt = request.query_params.get("format", "json").strip().lower()
        if export_fmt == "pdf":
            pdf_bytes = render_xai_pdf_bytes(bundle)
            response = HttpResponse(pdf_bytes, content_type="application/pdf")
            response["Content-Disposition"] = f'attachment; filename="jobguard-report-{job.id}.pdf"'
            return response
        return Response(bundle, status=status.HTTP_200_OK)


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


class BulkJobAnalyzeView(APIView):
    """Ingest CSV upload or JSON list of job postings for batch analysis."""

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        rows: list[dict[str, Any]] = []
        filename = "payload.json"

        uploaded = request.FILES.get("file")
        if uploaded is not None:
            filename = uploaded.name[:255]
            raw_text = uploaded.read().decode("utf-8", errors="replace")
            reader = csv.DictReader(io.StringIO(raw_text))
            rows = [dict(row) for row in reader]
        elif isinstance(request.data.get("items"), list):
            rows = [item for item in request.data["items"] if isinstance(item, dict)]
        else:
            return Response(
                {"detail": "Provide either a CSV file upload ('file') or JSON array ('items')."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not rows:
            return Response(
                {"detail": "No job posting rows found in batch input."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        batch = BulkJobBatch.objects.create(
            uploaded_by=request.user,
            filename=filename,
            total_rows=len(rows),
        )
        dispatch_bulk_batch(batch, rows)
        batch.refresh_from_db()
        return Response(BulkJobBatchSerializer(batch).data, status=status.HTTP_202_ACCEPTED)


class BulkJobBatchDetailView(APIView):
    """Retrieve bulk analysis batch progress and summary."""

    permission_classes = [IsAuthenticated, IsOwnerOrAnalystOrAdmin]
    owner_field = "uploaded_by"

    def get(self, request: Request, batch_id: str) -> Response:
        batch = get_object_or_404(BulkJobBatch, id=batch_id)
        self.check_object_permissions(request, batch)
        return Response(BulkJobBatchSerializer(batch).data, status=status.HTTP_200_OK)
