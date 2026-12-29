"""Metrics HTTP server for the Celery worker main process.

The worker runs its own ``/metrics`` endpoint (process/child memory, plus any
in-process metrics aggregated from the prefork children via ``prometheus_client``
multiprocess mode). Those values are inherently process-local and cannot be
derived from the database. The endpoint is started from the ``worker_ready``
signal, which only fires once in the worker *main* process — never in ``beat``,
the web app, or the prefork children.
"""

import os

from celery.signals import worker_ready
from django.conf import settings


def _multiproc_dir() -> str | None:
    """Return ``PROMETHEUS_MULTIPROC_DIR`` when set, else ``None``."""
    return os.environ.get("PROMETHEUS_MULTIPROC_DIR") or None


def _ensure_multiproc_dir() -> None:
    """Create the multiprocess metrics directory when configured.

    Must exist before any child writes a metric file (and before the
    ``MultiProcessCollector`` first reads it).
    """
    path = _multiproc_dir()
    if path:
        os.makedirs(path, exist_ok=True)


def _build_worker_registry():
    """Assemble the worker's metrics registry (no HTTP server).

    Exposed for testability: the same registry is used by the ``/metrics``
    endpoint. When ``PROMETHEUS_MULTIPROC_DIR`` is set, a ``MultiProcessCollector``
    aggregates counters/histograms/gauges produced by the prefork children (e.g.
    TTS ``ai_call`` duration and the TTS circuit-breaker state).
    """
    # Imported lazily so importing this module (from config.celery) never pulls
    # in Django models before the app registry is ready.
    from prometheus_client import (
        CollectorRegistry,
        GCCollector,
        PlatformCollector,
        ProcessCollector,
    )
    from prometheus_client.multiprocess import MultiProcessCollector

    from apps.metrics.collectors import WorkerMemoryCollector

    registry = CollectorRegistry()
    registry.register(WorkerMemoryCollector())
    _ensure_multiproc_dir()
    if _multiproc_dir():
        MultiProcessCollector(registry, path=_multiproc_dir())
    # These self-register when passed a registry; give them the worker's
    # dedicated registry so they don't clash with the web process's default.
    ProcessCollector(registry=registry)
    PlatformCollector(registry=registry)
    GCCollector(registry=registry)
    return registry


def _on_worker_ready(sender, **kwargs) -> None:
    if not getattr(settings, "METRICS_ENABLED", True):
        return
    from prometheus_client import start_http_server

    start_http_server(settings.CELERY_METRICS_PORT, registry=_build_worker_registry())


def start_worker_metrics_server() -> None:
    """Create the multiprocess dir and connect the worker-ready hook."""
    _ensure_multiproc_dir()
    worker_ready.connect(_on_worker_ready, weak=False)
