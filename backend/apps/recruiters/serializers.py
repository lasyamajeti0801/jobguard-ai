"""DRF serializers for Company and RecruiterProfile endpoints."""

from __future__ import annotations

from typing import Any

from rest_framework import serializers

from apps.recruiters.models import (
    Company,
    RecruiterNotification,
    RecruiterProfile,
    VerificationRequest,
)


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = [
            "id",
            "name",
            "website_url",
            "official_domain",
            "industry",
            "registration_number",
            "bio",
            "is_verified",
            "created_at",
        ]
        read_only_fields = ["id", "is_verified", "created_at"]


class RecruiterProfileSerializer(serializers.ModelSerializer):
    company = CompanySerializer(read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(source="user.full_name", read_only=True)

    class Meta:
        model = RecruiterProfile
        fields = [
            "id",
            "user_email",
            "full_name",
            "company",
            "work_email",
            "email_domain",
            "is_disposable_email",
            "domain_matches_company",
            "phone_number",
            "linkedin_url",
            "verification_status",
            "reputation_score",
            "risk_score",
            "risk_indicators",
            "duplicate_cluster_id",
            "updated_at",
        ]


class RecruiterProfileUpdateSerializer(serializers.Serializer):
    work_email = serializers.EmailField(required=False, allow_blank=True)
    phone_number = serializers.CharField(required=False, allow_blank=True, max_length=40)
    linkedin_url = serializers.CharField(required=False, allow_blank=True, max_length=500)
    company_name = serializers.CharField(required=False, allow_blank=True, max_length=200)
    company_website_url = serializers.CharField(required=False, allow_blank=True, max_length=500)
    company_official_domain = serializers.CharField(required=False, allow_blank=True, max_length=255)
    company_industry = serializers.CharField(required=False, allow_blank=True, max_length=120)
    company_registration_number = serializers.CharField(required=False, allow_blank=True, max_length=100)
    company_bio = serializers.CharField(required=False, allow_blank=True)

    def update_profile(self, profile: RecruiterProfile, validated_data: dict[str, Any]) -> RecruiterProfile:
        if "work_email" in validated_data:
            email = validated_data["work_email"].strip().lower()
            profile.work_email = email
            profile.email_domain = email.split("@", 1)[1] if "@" in email else ""
        if "phone_number" in validated_data:
            profile.phone_number = validated_data["phone_number"].strip()
        if "linkedin_url" in validated_data:
            profile.linkedin_url = validated_data["linkedin_url"].strip()

        company_fields = {
            "name": validated_data.get("company_name"),
            "website_url": validated_data.get("company_website_url"),
            "official_domain": validated_data.get("company_official_domain"),
            "industry": validated_data.get("company_industry"),
            "registration_number": validated_data.get("company_registration_number"),
            "bio": validated_data.get("company_bio"),
        }
        has_company_input = any(v is not None for v in company_fields.values())
        if has_company_input:
            company = profile.company or Company(name=(company_fields["name"] or "Unnamed Company").strip())
            if company_fields["name"] is not None and company_fields["name"].strip():
                company.name = company_fields["name"].strip()
            if company_fields["website_url"] is not None:
                company.website_url = company_fields["website_url"].strip()
            if company_fields["official_domain"] is not None:
                company.official_domain = company_fields["official_domain"].strip().lower()
            if company_fields["industry"] is not None:
                company.industry = company_fields["industry"].strip()
            if company_fields["registration_number"] is not None:
                company.registration_number = company_fields["registration_number"].strip()
            if company_fields["bio"] is not None:
                company.bio = company_fields["bio"].strip()
            company.save()
            profile.company = company

        profile.save()
        return profile


class VerificationRequestSerializer(serializers.ModelSerializer):
    recruiter_email = serializers.EmailField(source="recruiter.user.email", read_only=True)
    reviewed_by_email = serializers.EmailField(source="reviewed_by.email", read_only=True, default=None)

    class Meta:
        model = VerificationRequest
        fields = [
            "id",
            "recruiter",
            "recruiter_email",
            "document_path",
            "notes",
            "status",
            "reviewed_by",
            "reviewed_by_email",
            "review_comment",
            "created_at",
            "reviewed_at",
        ]
        read_only_fields = [
            "id",
            "recruiter",
            "status",
            "reviewed_by",
            "review_comment",
            "created_at",
            "reviewed_at",
        ]


class VerificationRequestCreateSerializer(serializers.Serializer):
    document_path = serializers.CharField(max_length=500, required=True, allow_blank=False)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class VerificationReviewSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["APPROVE", "FLAG", "REJECT"])
    review_comment = serializers.CharField(required=False, allow_blank=True, default="")


class RecruiterNotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecruiterNotification
        fields = ["id", "title", "message", "status_snapshot", "is_read", "created_at"]
