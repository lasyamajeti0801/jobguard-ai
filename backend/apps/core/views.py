"""Core system health and metadata endpoints."""

from django.db import connection
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthCheckView(APIView):
    """Return service liveness, database connectivity, and AI responsibility notice."""

    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        db_ok = True
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception:
            db_ok = False

        http_status = status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE
        return Response(
            {
                "service": "JobGuard AI API",
                "version": "0.1.0",
                "status": "healthy" if db_ok else "degraded",
                "database": "connected" if db_ok else "unavailable",
                "disclaimer": (
                    "Risk scores are probabilistic indicators for decision support "
                    "and do not constitute definitive proof of fraud."
                ),
            },
            status=http_status,
        )
