"""DRF serializers for analysis and scam typology endpoints."""

from rest_framework import serializers

from apps.analysis.models import ScoringConfig
from apps.analysis.risk_bands import ThresholdConfig
from apps.jobs.models import EmploymentType


class ScamTypologyRequestSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    description = serializers.CharField(required=True, allow_blank=False)
    salary_min = serializers.FloatField(required=False, allow_null=True, default=None)
    salary_max = serializers.FloatField(required=False, allow_null=True, default=None)
    salary_currency = serializers.CharField(max_length=10, required=False, default="USD")
    employment_type = serializers.CharField(max_length=20, required=False, default="UNKNOWN")


class ScoringConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = ScoringConfig
        fields = [
            "id",
            "threshold_low_max",
            "threshold_moderate_max",
            "threshold_suspicious_max",
            "threshold_high_max",
            "ensemble_weights",
            "updated_at",
        ]
        read_only_fields = ["id", "updated_at"]

    def validate(self, attrs: dict) -> dict:
        inst: ScoringConfig | None = getattr(self, "instance", None)
        low = attrs.get("threshold_low_max", inst.threshold_low_max if inst else 20.0)
        mod = attrs.get("threshold_moderate_max", inst.threshold_moderate_max if inst else 40.0)
        susp = attrs.get("threshold_suspicious_max", inst.threshold_suspicious_max if inst else 60.0)
        high = attrs.get("threshold_high_max", inst.threshold_high_max if inst else 80.0)

        try:
            ThresholdConfig(low_max=low, moderate_max=mod, suspicious_max=susp, high_max=high)
        except ValueError as exc:
            raise serializers.ValidationError({"thresholds": str(exc)})

        if "ensemble_weights" in attrs:
            weights = attrs["ensemble_weights"]
            if not isinstance(weights, dict) or not weights:
                raise serializers.ValidationError({"ensemble_weights": "Must be a non-empty weight mapping."})
            if any(float(v) < 0.0 for v in weights.values()) or sum(float(v) for v in weights.values()) <= 0.0:
                raise serializers.ValidationError(
                    {"ensemble_weights": "Weights must be non-negative with a positive sum."}
                )
        return attrs


class RealtimeScoreRequestSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=255, required=True)
    company_name = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    company_profile = serializers.CharField(required=False, allow_blank=True, default="")
    description = serializers.CharField(required=True, allow_blank=False)
    requirements = serializers.CharField(required=False, allow_blank=True, default="")
    benefits = serializers.CharField(required=False, allow_blank=True, default="")
    salary_min = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, allow_null=True)
    salary_max = serializers.DecimalField(max_digits=12, decimal_places=2, required=False, allow_null=True)
    salary_currency = serializers.CharField(max_length=10, required=False, default="USD")
    employment_type = serializers.ChoiceField(choices=EmploymentType.choices, required=False, default=EmploymentType.UNKNOWN)
    location = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    is_remote = serializers.BooleanField(required=False, default=False)
    contact_email = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    contact_phone = serializers.CharField(max_length=50, required=False, allow_blank=True, default="")
    application_url = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")
