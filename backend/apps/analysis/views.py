"""API views for scam typology classification and AI analysis endpoints."""

from __future__ import annotations

from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analysis.scam_detectors.aggregator import classify_scam_typologies
from apps.analysis.serializers import ScamTypologyRequestSerializer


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
