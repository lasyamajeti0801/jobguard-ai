"""DRF serializers for URL security check endpoints."""

from rest_framework import serializers

from apps.security_checks.models import URLCheck


class URLCheckRequestSerializer(serializers.Serializer):
    url = serializers.CharField(max_length=2048, required=True, allow_blank=False)
    declared_company_name = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    expected_domain = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")


class URLCheckSerializer(serializers.ModelSerializer):
    class Meta:
        model = URLCheck
        fields = [
            "id",
            "raw_url",
            "normalized_domain",
            "is_https",
            "is_shortener",
            "impersonated_brand",
            "lexical_features",
            "risk_score",
            "risk_indicators",
            "created_at",
        ]
