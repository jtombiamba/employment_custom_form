"""Metrics HTTP server for the Celery worker main process.

The worker runs its own ``/metrics`` endpoint (process/child memory) because
those values are inherently process-local and cannot be derived from the
database. The endpoint is started from the ``worker_ready`` signal, which only
fires once in the worker *main* process — never in ``beat``, the web app, or the
prefork children.
"""

from celery.signals import worker_ready
from django.conf import settings


def _on_worker_ready(sender, **kwargs) -> None:
    if not getattr(settings, "METRICS_ENABLED", True):
        return
    # Imported lazily so importing this module (from config.celery) never pulls
    # in Django models before the app registry is ready.
    from prometheus_client import CollectorRegistry, start_http_server

    from apps.metrics.collectors import WorkerMemoryCollector

    registry = CollectorRegistry()
    registry.register(WorkerMemoryCollector())
    start_http_server(settings.CELERY_METRICS_PORT, registry=registry)


def start_worker_metrics_server() -> None:
    """Connect the worker-ready hook that starts the metrics server."""
    worker_ready.connect(_on_worker_ready, weak=False)
