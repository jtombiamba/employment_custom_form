"""Scrape-time Prometheus collectors.

``BusinessMetricsCollector`` derives durable-job and AI-usage metrics from
Postgres (the source of truth) via the owning apps' selectors, so it works from
a single process regardless of how many Celery worker children produced the
data. ``WorkerMemoryCollector`` reports each Celery worker child's RSS from the
worker's main process.
"""

import socket
from collections.abc import Generator

import psutil
from prometheus_client.metrics_core import (
    CounterMetricFamily,
    GaugeMetricFamily,
    HistogramMetricFamily,
    Metric,
)
from prometheus_client.registry import Collector

from apps.jobs import selectors as jobs_selectors
from apps.quests import selectors as quests_selectors

JOB_DURATION_BOUNDS = [1.0, 5.0, 30.0, 60.0, 300.0, 1800.0, 3600.0]
JOB_ATTEMPTS_BOUNDS = [0.0, 1.0, 2.0, 3.0, 5.0, 10.0]


def _histogram_buckets(
    values: list[float], bounds: list[float]
) -> tuple[list[tuple[str, float]], float]:
    """Return ``(cumulative buckets incl. +Inf, sum)`` for ``values``."""
    buckets = [
        (str(bound), float(sum(1 for v in values if v <= bound))) for bound in bounds
    ]
    buckets.append(("+Inf", float(len(values))))
    return buckets, float(sum(values))


class BusinessMetricsCollector(Collector):
    """Expose durable-job and token-usage metrics derived from the database."""

    def collect(self) -> Generator[Metric, None, None]:
        yield from self._job_status_gauge()
        yield from self._job_duration_histogram()
        yield from self._job_attempts_histogram()
        yield from self._token_usage_counters()

    def _job_status_gauge(self) -> Generator[Metric, None, None]:
        family = GaugeMetricFamily(
            "kids_jobs",
            "Current number of durable jobs by status.",
            labels=["status"],
        )
        for status, count in jobs_selectors.job_counts_by_status().items():
            family.add_metric([status], count)
        yield family

    def _job_duration_histogram(self) -> Generator[Metric, None, None]:
        family = HistogramMetricFamily(
            "kids_job_duration_seconds",
            "Duration of terminal jobs in seconds.",
            labels=["status"],
        )
        by_status: dict[str, list[float]] = {}
        for status, duration in jobs_selectors.job_durations_by_status():
            by_status.setdefault(status, []).append(duration)
        for status, values in sorted(by_status.items()):
            buckets, total = _histogram_buckets(values, JOB_DURATION_BOUNDS)
            family.add_metric([status], buckets, sum_value=total)
        yield family

    def _job_attempts_histogram(self) -> Generator[Metric, None, None]:
        family = HistogramMetricFamily(
            "kids_job_attempts_before_success",
            "Number of retries (times back to pending) before a job succeeded.",
            labels=[],
        )
        attempts = [float(a) for a in jobs_selectors.job_attempts_before_success()]
        buckets, total = _histogram_buckets(attempts, JOB_ATTEMPTS_BOUNDS)
        family.add_metric([], buckets, sum_value=total)
        yield family

    def _token_usage_counters(self) -> Generator[Metric, None, None]:
        calls = CounterMetricFamily(
            "kids_ai_calls_total",
            "Number of AI calls by capability and provider.",
            labels=["capability", "provider"],
        )
        tokens = CounterMetricFamily(
            "kids_ai_tokens_total",
            "Total tokens consumed by capability and provider.",
            labels=["capability", "provider"],
        )
        prompt = CounterMetricFamily(
            "kids_ai_prompt_tokens_total",
            "Total prompt tokens consumed by capability and provider.",
            labels=["capability", "provider"],
        )
        completion = CounterMetricFamily(
            "kids_ai_completion_tokens_total",
            "Total completion tokens consumed by capability and provider.",
            labels=["capability", "provider"],
        )
        for row in quests_selectors.token_usage_metrics():
            labels = [row["capability"], row["provider"]]
            calls.add_metric(labels, row["calls"])
            tokens.add_metric(labels, row["tokens"] or 0)
            prompt.add_metric(labels, row["prompt_tokens"] or 0)
            completion.add_metric(labels, row["completion_tokens"] or 0)
        yield calls
        yield tokens
        yield prompt
        yield completion


class WorkerMemoryCollector(Collector):
    """Report each Celery worker child's current resident set size."""

    def __init__(self) -> None:
        self._parent = psutil.Process()
        self._hostname = socket.gethostname()

    def collect(self) -> Generator[Metric, None, None]:
        family = GaugeMetricFamily(
            "kids_celery_worker_mem_rss_bytes",
            "Resident set size of each Celery worker child process in bytes.",
            labels=["pid", "hostname"],
        )
        total = 0
        for child in self._parent.children(recursive=True):
            try:
                rss = child.memory_info().rss
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
            family.add_metric([str(child.pid), self._hostname], rss)
            total += rss
        yield family

        total_family = GaugeMetricFamily(
            "kids_celery_worker_mem_rss_total_bytes",
            "Total resident set size across Celery worker children in bytes.",
            labels=[],
        )
        total_family.add_metric([], total)
        yield total_family
