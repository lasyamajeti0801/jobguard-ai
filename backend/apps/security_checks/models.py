"""Database models for URL, document, and message security checks."""

from __future__ import annotations

import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class URLCheck(models.Model):
    """Persisted static phishing and lexical risk inspection of an application URL."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="url_checks",
    )
    raw_url = models.CharField(max_length=2048)
    normalized_domain = models.CharField(max_length=255, blank=True, default="", db_index=True)
    is_https = models.BooleanField(default=False)
    is_shortener = models.BooleanField(default=False)
    impersonated_brand = models.CharField(max_length=200, blank=True, default="")
    lexical_features = models.JSONField(default=dict, blank=True)
    risk_score = models.FloatField(default=0.0)
    risk_indicators = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False, db_index=True)

    class Meta:
        db_table = "security_url_check"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"URLCheck({self.normalized_domain}, score={self.risk_score})"
