"""Durable job lifecycle helpers: enqueue, dispatch, and execute."""

import logging
import random
import uuid
from datetime import datetime, timedelta
from typing import Any

from django.utils import timezone

from apps.jobs.handlers import get_handler
from apps.jobs.models import Job

logger = logging.getLogger(__name__)

BACKOFF_BASE_SECONDS = 2
BACKOFF_CAP_SECONDS = 3600
DISPATCH_BATCH_SIZE = 100
STUCK_TIMEOUT_SECONDS = 30 * 60


def enqueue(
    name: str,
    payload: dict[str, Any] | None = None,
    *,
    dedupe_key: str | None = None,
    max_attempts: int = 5,
    run_at: datetime | None = None,
) -> Job:
    """Create a pending job row. Call within the caller's transaction."""
    return Job.objects.create(
        name=name,
        payload=payload or {},
        dedupe_key=dedupe_key,
        max_attempts=max_attempts,
        run_at=run_at or timezone.now(),
    )


def backoff_delay(attempts: int) -> float:
    """Exponential backoff (seconds) with jitter, capped at an hour."""
    seconds = min(BACKOFF_BASE_SECONDS * (2**attempts), BACKOFF_CAP_SECONDS)
    return seconds + random.uniform(0, seconds * 0.2)


def due_job_ids(limit: int = DISPATCH_BATCH_SIZE) -> list[uuid.UUID]:
    """Return the ids of pending jobs whose ``run_at`` is now or in the past."""
    now = timezone.now()
    return list(
        Job.objects.filter(status="pending", run_at__lte=now)
        .order_by("created_at")
        .values_list("id", flat=True)[:limit]
    )


def run_job(job_id: uuid.UUID) -> Job | None:
    """Claim and execute a single pending job.

    Returns the job, or ``None`` if it was already claimed or missing.
    Failures are rescheduled with backoff or dead-lettered; they are never
    re-raised so Celery treats the dispatch as successful and the database
    drives retries.
    """
    now = timezone.now()
    claimed = Job.objects.filter(id=job_id, status="pending").update(
        status="processing", locked_at=now
    )
    if not claimed:
        return None
    job = Job.objects.get(id=job_id)

    try:
        get_handler(job.name)(**job.payload)
    except Exception as exc:  # noqa: BLE001
        logger.error(
            "Job failed job_id=%s name=%s attempts=%s error=%s",
            job.id,
            job.name,
            job.attempts + 1,
            exc,
        )
        _mark_failure(job, exc)
        return job

    job.status = "succeeded"
    job.save(update_fields=["status", "updated_at"])
    logger.info("Job succeeded job_id=%s name=%s", job.id, job.name)
    return job


def reap_stuck_jobs(timeout_seconds: int = STUCK_TIMEOUT_SECONDS) -> int:
    """Reset ``processing`` jobs stuck beyond ``timeout_seconds`` back to pending."""
    cutoff = timezone.now() - timedelta(seconds=timeout_seconds)
    count = Job.objects.filter(status="processing", locked_at__lt=cutoff).update(
        status="pending", locked_at=None
    )
    if count:
        logger.warning("Reaped %d stuck jobs", count)
    return count


def _mark_failure(job: Job, exc: Exception) -> None:
    job.attempts += 1
    job.last_error = str(exc)[:2000]
    if job.attempts >= job.max_attempts:
        job.status = "dead"
    else:
        job.status = "pending"
        job.run_at = timezone.now() + timedelta(seconds=_retry_delay(job, exc))
    job.save(update_fields=["attempts", "last_error", "status", "run_at", "updated_at"])


def _retry_delay(job: Job, exc: Exception) -> float:
    """Delay before the next attempt.

    Honors an explicit ``retry_after`` (seconds) on the exception — e.g. a
    rate-limit response that reschedules to the next quota window — falling back
    to exponential backoff with jitter.
    """
    retry_after = getattr(exc, "retry_after", None)
    if retry_after is not None:
        return float(retry_after)
    return backoff_delay(job.attempts)
