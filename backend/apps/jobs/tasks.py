import logging

from celery import shared_task

from apps.jobs import service

logger = logging.getLogger(__name__)


@shared_task
def run_due_jobs(limit=None):
    """Dispatch pending jobs whose ``run_at`` is due to ``execute_job``."""
    limit = limit or service.DISPATCH_BATCH_SIZE
    job_ids = service.due_job_ids(limit)
    for job_id in job_ids:
        execute_job.delay(str(job_id))
    if job_ids:
        logger.info("Dispatched %d due jobs", len(job_ids))
    return f"Dispatched {len(job_ids)} jobs"


@shared_task
def execute_job(job_id):
    """Execute a single job (claim happens inside :func:`service.run_job`)."""
    return service.run_job(job_id)


@shared_task
def reap_stuck_jobs(timeout_seconds=None):
    """Reset processing jobs stuck past their timeout back to pending."""
    timeout = timeout_seconds or service.STUCK_TIMEOUT_SECONDS
    return service.reap_stuck_jobs(timeout)
