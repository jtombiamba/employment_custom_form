"""Read-only query helpers for durable job metrics.

Prometheus metric collectors read from the database via these functions instead
of touching the ORM directly (reads belong in selectors, mirroring the rest of
the codebase).
"""

from django.db.models import Count

from apps.jobs.models import Job

TERMINAL_STATUSES = ("succeeded", "dead")


def job_counts_by_status() -> dict[str, int]:
    """Return the number of jobs grouped by status."""
    rows = Job.objects.values("status").annotate(n=Count("id"))
    return {row["status"]: row["n"] for row in rows}


def job_durations_by_status() -> list[tuple[str, float]]:
    """Return ``(status, duration_seconds)`` for every terminal job.

    Duration is the time between claiming (``locked_at``) and the final save
    (``updated_at``), computed in Python so it stays portable across PostgreSQL
    and SQLite (test) backends.
    """
    rows = Job.objects.filter(
        status__in=TERMINAL_STATUSES, locked_at__isnull=False
    ).values_list("status", "updated_at", "locked_at")
    return [
        (status, (updated_at - locked_at).total_seconds())
        for status, updated_at, locked_at in rows
    ]


def job_attempts_before_success() -> list[int]:
    """Return the ``attempts`` count of every succeeded job.

    ``attempts`` increments once per failed retry, so it equals the number of
    times the job was put back into ``pending`` before finally succeeding.
    """
    return list(
        Job.objects.filter(status="succeeded").values_list("attempts", flat=True)
    )
