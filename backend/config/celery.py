"""Celery application configuration with graceful fallback when Celery is not installed."""

from __future__ import annotations

import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

try:
    from celery import Celery

    celery_app = Celery("jobguard")
    celery_app.config_from_object("django.conf:settings", namespace="CELERY")
    celery_app.autodiscover_tasks()
except ImportError:  # pragma: no cover - local/minimal envs without celery installed
    celery_app = None
