"""Span instrumentation for AI provider API calls."""

from __future__ import annotations

import time
from collections.abc import Generator
from contextlib import contextmanager

from opentelemetry import trace
from opentelemetry.trace import Span, SpanKind, Status, StatusCode

from apps.metrics.metrics import record_ai_call_duration
from config.tracing import correlation_id

_TRACER = trace.get_tracer("apps.quests.services.providers")


@contextmanager
def ai_call(
    *, provider: str, capability: str, model: str
) -> Generator[Span, None, None]:
    """Open a CLIENT span around a single AI provider call.

    Yields the span so callers can attach call-specific attributes (token
    counts, dimensions, audio size). When the wrapped call raises, the span is
    marked with an error status and the exception is re-raised.
    """
    with _TRACER.start_as_current_span(
        f"ai.{capability}.call", kind=SpanKind.CLIENT
    ) as span:
        span.set_attribute("ai.provider", provider)
        span.set_attribute("ai.capability", capability)
        span.set_attribute("ai.model", model)
        guid = correlation_id()
        if guid:
            span.set_attribute("correlation_id", guid)

        start = time.monotonic()
        status = "ok"
        try:
            yield span
        except Exception as exc:
            status = "error"
            span.set_attribute("ai.error_type", type(exc).__name__)
            status_code = getattr(exc, "status_code", None)
            if status_code is not None:
                span.set_attribute("ai.status_code", status_code)
            span.record_exception(exc)
            span.set_status(Status(StatusCode.ERROR))
            raise
        finally:
            duration_ms = round((time.monotonic() - start) * 1000, 3)
            span.set_attribute("ai.status", status)
            span.set_attribute("ai.duration_ms", duration_ms)
            record_ai_call_duration(capability, provider, duration_ms / 1000)
