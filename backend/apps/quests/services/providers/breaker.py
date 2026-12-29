"""In-memory circuit breaker guarding AI provider calls.

Each ``(capability, provider)`` pair gets its own breaker. Transient upstream
failures (network/timeouts, 429, 5xx) trip the breaker so it fails fast during
an outage instead of hammering the provider. Client errors (4xx) do not trip.
"""

import logging
import time
from collections.abc import Callable
from typing import Any

from django.conf import settings

from apps.metrics.metrics import set_circuit_breaker_state
from apps.quests.services.providers.base import CircuitOpenError

logger = logging.getLogger(__name__)

_BREAKERS: dict = {}
_TRANSIENT_STATUS_CODES = {429}


def _is_transient_error(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    if status is None:
        return True  # network / timeout / unexpected
    return status >= 500 or status in _TRANSIENT_STATUS_CODES


class CircuitBreaker:
    """``closed -> open -> half-open`` state machine."""

    def __init__(
        self,
        key: str,
        *,
        failure_threshold: int,
        cooldown_seconds: int,
        capability: str | None = None,
        provider: str | None = None,
    ) -> None:
        self.key = key
        self.capability = capability
        self.provider = provider
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self._failure_count = 0
        self._opened_at: float | None = None
        self._set_state(0)

    def _set_state(self, state: int) -> None:
        """Publish the breaker state (only for breakers created via get_breaker)."""
        if self.capability is None or self.provider is None:
            return
        set_circuit_breaker_state(self.capability, self.provider, state)

    def _cooldown_elapsed(self) -> bool:
        return (
            self._opened_at is not None
            and time.monotonic() - self._opened_at >= self.cooldown_seconds
        )

    def call(self, func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        if self._opened_at is not None and not self._cooldown_elapsed():
            raise CircuitOpenError(f"Circuit open: {self.key}")
        # Closed or half-open (cooldown elapsed): allow the call as a probe.
        if self._opened_at is not None:
            self._set_state(2)
        self._opened_at = None
        try:
            result = func(*args, **kwargs)
        except Exception as exc:
            if _is_transient_error(exc):
                self.record_failure()
            raise
        self.record_success()
        return result

    def record_failure(self) -> None:
        self._failure_count += 1
        if self._failure_count >= self.failure_threshold:
            self._opened_at = time.monotonic()
            self._set_state(1)
            logger.warning(
                "Circuit opened key=%s failures=%d", self.key, self._failure_count
            )

    def record_success(self) -> None:
        self._failure_count = 0
        self._opened_at = None
        self._set_state(0)


def get_breaker(capability: str, provider: str) -> CircuitBreaker | None:
    """Return the breaker for ``(capability, provider)``, or ``None`` if disabled."""
    if not settings.AI_CIRCUIT_BREAKER_ENABLED:
        return None
    key = (capability, provider)
    breaker = _BREAKERS.get(key)
    if breaker is None:
        if capability == "tts":
            failure_threshold = settings.AI_CIRCUIT_BREAKER_FAILURE_THRESHOLD_TTS
            cooldown_seconds = settings.AI_CIRCUIT_BREAKER_COOLDOWN_SECONDS_TTS
        else:
            failure_threshold = settings.AI_CIRCUIT_BREAKER_FAILURE_THRESHOLD
            cooldown_seconds = settings.AI_CIRCUIT_BREAKER_COOLDOWN_SECONDS
        breaker = CircuitBreaker(
            key=f"{capability}/{provider}",
            failure_threshold=failure_threshold,
            cooldown_seconds=cooldown_seconds,
            capability=capability,
            provider=provider,
        )
        _BREAKERS[key] = breaker
    return breaker


def reset_breakers() -> None:
    """Clear all breaker state (used in tests)."""
    _BREAKERS.clear()
