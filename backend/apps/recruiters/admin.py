"""Admin registration for recruiter models."""

from django.contrib import admin

from apps.recruiters.models import Company, RecruiterProfile, VerificationRequest

admin.site.register(Company)
admin.site.register(RecruiterProfile)
admin.site.register(VerificationRequest)
