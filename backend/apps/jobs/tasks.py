"""Bulk job posting analysis execution and optional Celery task wrapper."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.utils import timezone

from apps.jobs.models import BatchStatus, BulkJobBatch
from apps.jobs.serializers import JobPostingCreateSerializer
from apps.jobs.services import evaluate_job_posting

try:
    from celery import shared_task
except ImportError:  # pragma: no cover - fallback when celery package is absent
    def shared_task(func):  # type: ignore[no-redef]
        return func


def run_bulk_batch(batch_id: str, rows: list[dict[str, Any]]) -> BulkJobBatch:
    """Process bulk job rows independently, isolating malformed entries without aborting."""
    batch = BulkJobBatch.objects.get(id=batch_id)
    batch.status = BatchStatus.PROCESSING
    batch.total_rows = len(rows)
    batch.save(update_fields=["status", "total_rows"])

    processed = 0
    failed = 0
    errors: list[str] = []

    for idx, row in enumerate(rows, start=1):
        serializer = JobPostingCreateSerializer(data=row)
        if not serializer.is_valid():
            failed += 1
            if len(errors) < 20:
                errors.append(f"Row {idx}: {serializer.errors}")
            continue
        job = serializer.save(submitted_by=batch.uploaded_by, batch=batch)
        evaluate_job_posting(job)
        processed += 1

    batch.processed_rows = processed
    batch.failed_rows = failed
    batch.status = BatchStatus.COMPLETED
    batch.error_summary = "\n".join(errors)
    batch.completed_at = timezone.now()
    batch.save(
        update_fields=["processed_rows", "failed_rows", "status", "error_summary", "completed_at"]
    )
    return batch


@shared_task
def process_bulk_batch_task(batch_id: str, rows: list[dict[str, Any]]) -> str:
    """Celery task entry point for asynchronous bulk job posting analysis."""
    batch = run_bulk_batch(batch_id, rows)
    return str(batch.id)


def dispatch_bulk_batch(batch: BulkJobBatch, rows: list[dict[str, Any]]) -> None:
    """Enqueue bulk batch via Celery when configured, otherwise execute synchronously."""
    use_async = bool(getattr(settings, "CELERY_BROKER_URL", "")) and hasattr(process_bulk_batch_task, "delay")
    eager = getattr(settings, "CELERY_TASK_ALWAYS_EAGER", True)
    if use_async and not eager:
        process_bulk_batch_task.delay(str(batch.id), rows)
    else:
        run_bulk_batch(str(batch.id), rows)
