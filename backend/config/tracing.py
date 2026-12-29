"""OpenTelemetry tracing bootstrap.

Tracing is opt-in: it is enabled only when ``OTEL_EXPORTER_OTLP_ENDPOINT`` is
set. In tests, local dev, and CI the endpoint is unset, so every entry point
here is a no-op and no collector is ever contacted.

The module is intentionally framework-agnostic at the top level so it can be
imported and called from the WSGI, ASGI, and Celery entry points without
dragging in the SDK until it is actually needed.
"""

from __future__ import annotations

import logging
import os
import time
from collections.abc import Generator
from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.trace import SpanKind, Status, StatusCode

logger = logging.getLogger(__name__)

_SERVICE_TRACER_NAME = "apps.services"
_SERVICE_TRACER = trace.get_tracer(_SERVICE_TRACER_NAME)

_ENDPOINT_ENV = "OTEL_EXPORTER_OTLP_ENDPOINT"
_SERVICE_ENV = "OTEL_SERVICE_NAME"
_DEFAULT_SERVICE = "kids-learning-game"

_INITIALIZED = False
_CELERY_CORRELATION_CONNECTED = False


def otlp_endpoint() -> str:
    """Return the configured OTLP endpoint, or an empty string when disabled."""
    return os.getenv(_ENDPOINT_ENV, "")


def enabled() -> bool:
    """Return True when an OTLP endpoint is configured."""
    return bool(otlp_endpoint())


def service_name(default: str = _DEFAULT_SERVICE) -> str:
    """Return the OTel service name, falling back to ``default``."""
    return os.getenv(_SERVICE_ENV) or default


def correlation_id() -> str | None:
    """Return the django-guid correlation ID for the current context, if any."""
    try:
        from django_guid import get_guid
    except ImportError:  # pragma: no cover - django-guid is always installed
        return None
    return get_guid()


@contextmanager
def service_span(
    name: str, *, attributes: dict | None = None
) -> Generator[object, None, None]:
    """Open an INTERNAL span around a service-layer operation.

    Mirrors :func:`apps.quests.services.providers.tracing.ai_call` but for local
    orchestration (not external calls): stamps the correlation ID, records the
    duration and, on error, the exception and error status. Yields the span so
    callers can attach result-specific attributes (counts, outcomes).

    Safe to call when tracing is disabled: the underlying tracer is a no-op and
    ``get_current_span`` returns a non-recording span.
    """
    with _SERVICE_TRACER.start_as_current_span(name, kind=SpanKind.INTERNAL) as span:
        if attributes:
            for key, value in attributes.items():
                span.set_attribute(key, value)
        guid = correlation_id()
        if guid:
            span.set_attribute("correlation_id", guid)
        start = time.monotonic()
        try:
            yield span
        except Exception as exc:
            span.record_exception(exc)
            span.set_status(Status(StatusCode.ERROR))
            raise
        finally:
            span.set_attribute(
                "service.duration_ms", round((time.monotonic() - start) * 1000, 3)
            )


def set_span_attribute(key: str, value) -> None:
    """Set an attribute on the current span, no-op when nothing is recording."""
    span = trace.get_current_span()
    if span.is_recording():
        span.set_attribute(key, value)


def init_tracing(service: str = _DEFAULT_SERVICE) -> None:
    """Configure the tracer provider and instrument Django and Celery.

    Does nothing when no OTLP endpoint is configured or when already
    initialized.
    """
    global _INITIALIZED
    if _INITIALIZED or not enabled():
        return

    endpoint = otlp_endpoint().rstrip("/")
    _configure_provider(endpoint, service_name(service))
    _instrument_django()
    _instrument_celery()
    _instrument_db()
    _INITIALIZED = True
    logger.info(
        "OpenTelemetry tracing enabled service=%s endpoint=%s", service, endpoint
    )


def _configure_provider(endpoint: str, service: str) -> None:
    """Build the tracer provider with an OTLP HTTP span exporter."""
    from opentelemetry import trace
    from opentelemetry.baggage.propagation import W3CBaggagePropagator
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.propagate import set_global_textmap
    from opentelemetry.propagators.composite import CompositePropagator
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.trace.propagation.tracecontext import (
        TraceContextTextMapPropagator,
    )

    provider = TracerProvider(resource=Resource.create({"service.name": service}))
    provider.add_span_processor(
        BatchSpanProcessor(OTLPSpanExporter(endpoint=f"{endpoint}/v1/traces"))
    )
    trace.set_tracer_provider(provider)
    set_global_textmap(
        CompositePropagator([TraceContextTextMapPropagator(), W3CBaggagePropagator()])
    )


def _instrument_django() -> None:
    """Instrument Django and stamp the server span with the correlation ID."""
    try:
        from opentelemetry.instrumentation.django import DjangoInstrumentor

        DjangoInstrumentor().instrument(response_hook=_django_response_hook)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Django instrumentation failed: %s", exc)


def _instrument_celery() -> None:
    """Instrument Celery and stamp task spans with the correlation ID."""
    try:
        from opentelemetry.instrumentation.celery import CeleryInstrumentor

        CeleryInstrumentor().instrument()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Celery instrumentation failed: %s", exc)
    _connect_celery_correlation()


def _instrument_db() -> None:
    """Instrument database drivers so queries emit CLIENT spans.

    Postgres (psycopg2) spans carry ``db.system``, the operation name (SELECT,
    INSERT, ...), and the affected table. Redis spans cover the broker, rate
    limiting, and runtime-config traffic. Each driver is instrumented
    independently so a missing driver never disables the others.
    """
    _instrument_psycopg2()
    _instrument_redis()


def _instrument_psycopg2() -> None:
    try:
        from opentelemetry.instrumentation.psycopg2 import Psycopg2Instrumentor

        Psycopg2Instrumentor().instrument()
    except Exception as exc:  # noqa: BLE001
        logger.warning("psycopg2 instrumentation failed: %s", exc)


def _instrument_redis() -> None:
    try:
        from opentelemetry.instrumentation.redis import RedisInstrumentor

        RedisInstrumentor().instrument()
    except Exception as exc:  # noqa: BLE001
        logger.warning("redis instrumentation failed: %s", exc)


def _connect_celery_correlation() -> None:
    """Stamp Celery task spans with the django-guid correlation ID."""
    global _CELERY_CORRELATION_CONNECTED
    if _CELERY_CORRELATION_CONNECTED:
        return
    try:
        from celery.signals import task_prerun
        from opentelemetry import trace

        def stamp(sender=None, **kwargs) -> None:
            guid = correlation_id()
            if guid:
                trace.get_current_span().set_attribute("correlation_id", guid)

        task_prerun.connect(stamp, weak=False)
        _CELERY_CORRELATION_CONNECTED = True
    except Exception as exc:  # noqa: BLE001
        logger.warning("Celery correlation stamping disabled: %s", exc)


def _django_response_hook(span, request, response) -> None:
    guid = correlation_id()
    if guid:
        span.set_attribute("correlation_id", guid)
