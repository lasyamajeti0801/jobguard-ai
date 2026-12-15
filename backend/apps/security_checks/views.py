"""API views for static URL and phishing risk scoring."""

from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import UserRole
from apps.security_checks.models import URLCheck
from apps.security_checks.serializers import URLCheckRequestSerializer, URLCheckSerializer
from apps.security_checks.url.scorer import URL_RISK_DISCLAIMER, score_url_risk


class URLCheckCreateView(APIView):
    """Evaluate a job application or recruitment link statically and persist URLCheck."""

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        serializer = URLCheckRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        raw_url = serializer.validated_data["url"].strip()
        company_name = serializer.validated_data.get("declared_company_name", "").strip()
        expected_domain = serializer.validated_data.get("expected_domain", "").strip()

        scored = score_url_risk(
            raw_url=raw_url,
            declared_company_name=company_name,
            expected_domain=expected_domain,
        )
        record = URLCheck.objects.create(
            submitted_by=request.user,
            raw_url=scored["raw_url"],
            normalized_domain=scored["normalized_domain"],
            is_https=scored["is_https"],
            is_shortener=scored["is_shortener"],
            impersonated_brand=scored["impersonated_brand"],
            lexical_features=scored["lexical_features"],
            risk_score=scored["risk_score"],
            risk_indicators=scored["risk_indicators"],
        )
        return Response(
            {
                "id": str(record.id),
                "raw_url": record.raw_url,
                "normalized_domain": record.normalized_domain,
                "is_https": record.is_https,
                "is_shortener": record.is_shortener,
                "impersonated_brand": record.impersonated_brand,
                "risk_score": record.risk_score,
                "risk_band": scored["risk_band"],
                "risk_indicators": record.risk_indicators,
                "lexical_features": record.lexical_features,
                "component_breakdown": scored["component_breakdown"],
                "disclaimer": URL_RISK_DISCLAIMER,
                "created_at": record.created_at,
            },
            status=status.HTTP_201_CREATED,
        )


class URLCheckListView(APIView):
    """List persisted URL checks scoped to owner (or all for Analysts/Admins)."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        role = getattr(request.user, "role", None)
        if role in (UserRole.FRAUD_ANALYST, UserRole.ADMIN):
            qs = URLCheck.objects.all()
        else:
            qs = URLCheck.objects.filter(submitted_by=request.user)
        return Response(URLCheckSerializer(qs[:50], many=True).data)
