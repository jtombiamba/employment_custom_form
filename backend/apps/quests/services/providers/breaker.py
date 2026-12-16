"""In-memory circuit breaker guarding AI provider calls.

Each ``(capability, provider)`` pair gets its own breaker. Transient upstream
failures (network/timeouts, 429, 5xx) trip the breaker so it fails fast during
an outage instead of hammering the provider. Client errors (4xx) do not trip.
"""

import logging
import time

from django.conf import settings

from apps.quests.services.providers.base import CircuitOpenError

logger = logging.getLogger(__name__)

_BREAKERS = {}
_TRANSIENT_STATUS_CODES = {429}


def _is_transient_error(exc):
    status = getattr(exc, "status_code", None)
    if status is None:
        return True  # network / timeout / unexpected
    return status >= 500 or status in _TRANSIENT_STATUS_CODES


class CircuitBreaker:
    """``closed -> open -> half-open`` state machine."""

    def __init__(self, key, *, failure_threshold, cooldown_seconds):
        self.key = key
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self._failure_count = 0
        self._opened_at = None

    def _cooldown_elapsed(self):
        return (
            self._opened_at is not None
            and time.monotonic() - self._opened_at >= self.cooldown_seconds
        )

    def call(self, func, *args, **kwargs):
        if self._opened_at is not None and not self._cooldown_elapsed():
            raise CircuitOpenError(f"Circuit open: {self.key}")
        # Closed or half-open (cooldown elapsed): allow the call as a probe.
        self._opened_at = None
        try:
            result = func(*args, **kwargs)
        except Exception as exc:
            if _is_transient_error(exc):
                self.record_failure()
            raise
        self.record_success()
        return result

    def record_failure(self):
        self._failure_count += 1
        if self._failure_count >= self.failure_threshold:
            self._opened_at = time.monotonic()
            logger.warning(
                "Circuit opened key=%s failures=%d", self.key, self._failure_count
            )

    def record_success(self):
        self._failure_count = 0
        self._opened_at = None


def get_breaker(capability, provider):
    """Return the breaker for ``(capability, provider)``, or ``None`` if disabled."""
    if not settings.AI_CIRCUIT_BREAKER_ENABLED:
        return None
    key = (capability, provider)
    breaker = _BREAKERS.get(key)
    if breaker is None:
        breaker = CircuitBreaker(
            key=f"{capability}/{provider}",
            failure_threshold=settings.AI_CIRCUIT_BREAKER_FAILURE_THRESHOLD,
            cooldown_seconds=settings.AI_CIRCUIT_BREAKER_COOLDOWN_SECONDS,
        )
        _BREAKERS[key] = breaker
    return breaker


def reset_breakers():
    """Clear all breaker state (used in tests)."""
    _BREAKERS.clear()
