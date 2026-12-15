"""Admin registration for security check models."""

from django.contrib import admin

from apps.security_checks.models import URLCheck

admin.site.register(URLCheck)
