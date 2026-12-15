"""API views for scam typology classification and AI analysis endpoints."""

from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdmin, IsAnalystOrAdmin
from apps.analysis.models import ScoringConfig
from apps.analysis.orchestrator import run_unified_prediction
from apps.analysis.scam_detectors.aggregator import classify_scam_typologies
from apps.analysis.serializers import (
    RealtimeScoreRequestSerializer,
    ScamTypologyRequestSerializer,
    ScoringConfigSerializer,
)
from apps.jobs.models import JobPosting


class ScamTypologyView(APIView):
    """Evaluate recruitment text across all Module 8 scam typology detectors."""

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        serializer = ScamTypologyRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        result = classify_scam_typologies(
            data["description"],
            title=data.get("title", ""),
            salary_min=data.get("salary_min"),
            salary_max=data.get("salary_max"),
            currency=data.get("salary_currency", "USD"),
            employment_type=data.get("employment_type", "UNKNOWN"),
        )
        return Response(result)


class ScoringConfigView(APIView):
    """Read (Analyst/Admin) or update (Admin) singleton risk thresholds and ensemble weights."""

    def get_permissions(self):
        if self.request.method == "PATCH":
            return [IsAdmin()]
        return [IsAnalystOrAdmin()]

    def get(self, request: Request) -> Response:
        cfg = ScoringConfig.get_solo()
        return Response(ScoringConfigSerializer(cfg).data)

    def patch(self, request: Request) -> Response:
        cfg = ScoringConfig.get_solo()
        serializer = ScoringConfigSerializer(cfg, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        updated = serializer.save(updated_by=request.user)
        return Response(ScoringConfigSerializer(updated).data)


class RealtimeScoreView(APIView):
    """Unified prediction orchestration endpoint persisting JobPosting, AnalysisResult, and XAIExplanation."""

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        serializer = RealtimeScoreRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        job = JobPosting.objects.create(submitted_by=request.user, **serializer.validated_data)
        recruiter_profile = getattr(request.user, "recruiter_profile", None)
        payload = run_unified_prediction(job, recruiter_profile=recruiter_profile)
        return Response(payload, status=status.HTTP_201_CREATED)
