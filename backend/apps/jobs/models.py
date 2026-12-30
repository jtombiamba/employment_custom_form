from django.db import models
from django.utils import timezone

from utils.models import TimestampMixin, UUIDMixin


class Job(UUIDMixin, TimestampMixin):
    """A durable background job, stored in Postgres as the source of truth.

    Jobs are only marked ``succeeded`` when their handler returns without
    raising; failures are rescheduled with exponential backoff up to
    ``max_attempts`` before being dead-lettered.
    """

    STATUS_CHOICES = (
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("succeeded", "Succeeded"),
        ("failed", "Failed"),
        ("dead", "Dead"),
    )

    name = models.CharField(max_length=255)
    payload = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    attempts = models.PositiveIntegerField(default=0)
    max_attempts = models.PositiveIntegerField(default=5)
    run_at = models.DateTimeField(default=timezone.now)
    locked_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True, default="")
    dedupe_key = models.CharField(max_length=255, unique=True, null=True, blank=True)

    class Meta:
        db_table = "jobs"
        indexes = [  # noqa: RUF012
            models.Index(fields=["status", "run_at"], name="jobs_status_run_at_idx")
        ]
        ordering = ["created_at"]  # noqa: RUF012

    def __str__(self):
        return f"{self.name} ({self.status})"
