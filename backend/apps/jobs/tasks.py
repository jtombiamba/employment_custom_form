import logging
from typing import Any

from celery import shared_task

from apps.jobs import service

logger = logging.getLogger(__name__)


@shared_task
def run_due_jobs(limit: int | None = None) -> str:
    """Dispatch pending jobs whose ``run_at`` is due to ``execute_job``."""
    limit = limit or service.DISPATCH_BATCH_SIZE
    job_ids = service.due_job_ids(limit)
    for job_id in job_ids:
        execute_job.delay(str(job_id))
    if job_ids:
        logger.info("Dispatched %d due jobs", len(job_ids))
    return f"Dispatched {len(job_ids)} jobs"


@shared_task
def execute_job(job_id: str) -> dict[str, Any]:
    """Execute a single job (claim happens inside :func:`service.run_job`)."""
    job = service.run_job(job_id)
    if job is None:
        return {"status": "skipped", "job_id": str(job_id)}
    return {"job_id": str(job.id), "name": job.name, "status": job.status}


@shared_task
def reap_stuck_jobs(timeout_seconds: int | None = None) -> int:
    """Reset processing jobs stuck past their timeout back to pending."""
    timeout = timeout_seconds or service.STUCK_TIMEOUT_SECONDS
    return service.reap_stuck_jobs(timeout)
