"""DRF serializers for analysis and scam typology endpoints."""

from rest_framework import serializers


class ScamTypologyRequestSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    description = serializers.CharField(required=True, allow_blank=False)
    salary_min = serializers.FloatField(required=False, allow_null=True, default=None)
    salary_max = serializers.FloatField(required=False, allow_null=True, default=None)
    salary_currency = serializers.CharField(max_length=10, required=False, default="USD")
    employment_type = serializers.CharField(max_length=20, required=False, default="UNKNOWN")
