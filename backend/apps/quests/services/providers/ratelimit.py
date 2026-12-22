"""Per-provider rate limiting for TTS (backpressure).

TTS is fired in bursts (narration + hint per challenge), which trips upstream
429 rate-limits. This module throttles synthesis *before* it reaches the
provider using a token bucket keyed per provider.

Two backends implement the same :class:`RateLimiter` protocol:

* :class:`MemoryRateLimiter` — per-process, for tests and single-worker setups.
* :class:`RedisRateLimiter` — shared across worker processes via an atomic Lua
  token-bucket script, so limits hold even when several Celery workers run.

The refill arithmetic lives in the pure :func:`token_bucket_allow` helper so it
can be unit-tested without a clock or a Redis server.
"""

import logging
import threading
import time
from dataclasses import dataclass
from typing import Protocol

from django.conf import settings

logger = logging.getLogger(__name__)

# KEYS[1] = bucket key (stores "tokens:last_refill").
# ARGV[1] = now (unix seconds), ARGV[2] = refill tokens/sec, ARGV[3] = capacity.
# Returns {allowed, retry_after_seconds}. A 1:1 port of ``token_bucket_allow``.
_LUA_TOKEN_BUCKET = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local rate = tonumber(ARGV[2])
local capacity = tonumber(ARGV[3])

local tokens = capacity
local last = now
local stored = redis.call('GET', key)
if stored then
    local sep = string.find(stored, ':')
    if sep then
        tokens = tonumber(string.sub(stored, 1, sep - 1))
        last = tonumber(string.sub(stored, sep + 1))
    end
end

local elapsed = now - last
if elapsed < 0 then elapsed = 0 end
tokens = math.min(capacity, tokens + elapsed * rate)

if tokens >= 1 then
    tokens = tokens - 1
    redis.call('SET', key, tokens .. ':' .. now,
        'PX', math.ceil((capacity / rate) * 1000) + 60000)
    return {1, 0}
end

local retry_after = (1 - tokens) / rate
redis.call('SET', key, tokens .. ':' .. last,
    'PX', math.ceil(retry_after * 1000) + 60000)
return {0, retry_after}
"""


@dataclass(frozen=True)
class RateLimitDecision:
    """Outcome of a rate-limit check."""

    allowed: bool
    retry_after: float  # seconds until a token becomes available


class RateLimiter(Protocol):
    """Limits the rate of an operation identified by ``key``."""

    def acquire(self, key: str) -> RateLimitDecision:
        """Return whether ``key`` may proceed now, and how long to wait if not."""


def token_bucket_allow(
    tokens: float,
    last_refill: float,
    now: float,
    *,
    refill_per_second: float,
    capacity: float,
) -> tuple[bool, float, float, float]:
    """Apply one token-bucket step.

    Returns ``(allowed, retry_after, new_tokens, new_last_refill)``. Disabled
    (``refill_per_second <= 0`` or ``capacity <= 0``) always allows.
    """
    if refill_per_second <= 0 or capacity <= 0:
        return True, 0.0, tokens, last_refill
    elapsed = max(0.0, now - last_refill)
    tokens = min(capacity, tokens + elapsed * refill_per_second)
    if tokens >= 1:
        return True, 0.0, tokens - 1, now
    return False, (1 - tokens) / refill_per_second, tokens, last_refill


class MemoryRateLimiter:
    """Thread-safe in-process token bucket (one bucket per key)."""

    def __init__(
        self,
        refill_per_second: float,
        capacity: float,
        *,
        clock=time.monotonic,
    ) -> None:
        self._refill_per_second = refill_per_second
        self._capacity = capacity
        self._clock = clock
        self._buckets: dict[str, tuple[float, float]] = {}
        self._lock = threading.Lock()

    def acquire(self, key: str) -> RateLimitDecision:
        with self._lock:
            tokens, last_refill = self._buckets.get(
                key, (self._capacity, self._clock())
            )
            allowed, retry_after, tokens, last_refill = token_bucket_allow(
                tokens,
                last_refill,
                self._clock(),
                refill_per_second=self._refill_per_second,
                capacity=self._capacity,
            )
            self._buckets[key] = (tokens, last_refill)
            return RateLimitDecision(allowed=allowed, retry_after=retry_after)


class RedisRateLimiter:
    """Redis-backed token bucket shared across worker processes."""

    def __init__(
        self,
        client,
        *,
        prefix: str,
        refill_per_second: float,
        capacity: float,
    ) -> None:
        self._client = client
        self._prefix = prefix
        self._refill_per_second = refill_per_second
        self._capacity = capacity

    def acquire(self, key: str) -> RateLimitDecision:
        result = self._client.eval(
            _LUA_TOKEN_BUCKET,
            1,
            f"{self._prefix}:{key}",
            time.time(),
            self._refill_per_second,
            self._capacity,
        )
        return RateLimitDecision(
            allowed=bool(int(result[0])), retry_after=float(result[1])
        )


def get_tts_rate_limiter(provider: str) -> RateLimiter | None:
    """Return the configured rate limiter for ``provider``, or ``None``.

    ``provider`` is the resolved TTS provider name (``"qwen"`` or ``"gemini"``).
    Returns ``None`` when rate limiting is disabled or the provider has no limit
    configured, so callers can skip throttling entirely.
    """
    if not settings.TTS_RATE_LIMIT_ENABLED:
        return None
    capacity, window = _provider_limits(provider)
    if not capacity or not window:
        return None
    refill_per_second = capacity / window
    if settings.TTS_RATE_LIMIT_BACKEND == "memory":
        return MemoryRateLimiter(refill_per_second, capacity)
    return RedisRateLimiter(
        _redis_client(),
        prefix=settings.TTS_RATE_LIMIT_REDIS_PREFIX,
        refill_per_second=refill_per_second,
        capacity=capacity,
    )


def _provider_limits(provider: str) -> tuple[float, float]:
    """Return ``(capacity, window_seconds)`` for a TTS provider."""
    if provider == "qwen":
        return (
            settings.TTS_QWEN_RATE_LIMIT,
            settings.TTS_QWEN_RATE_LIMIT_WINDOW_SECONDS,
        )
    if provider == "gemini":
        return (
            settings.TTS_GEMINI_DAILY_LIMIT,
            settings.TTS_GEMINI_DAILY_WINDOW_SECONDS,
        )
    if provider == "openrouter":
        return (
            settings.TTS_OPENROUTER_RATE_LIMIT,
            settings.TTS_OPENROUTER_RATE_LIMIT_WINDOW_SECONDS,
        )
    return 0, 0


def _redis_client():
    import redis

    return redis.from_url(settings.TTS_RATE_LIMIT_REDIS_URL, decode_responses=True)
