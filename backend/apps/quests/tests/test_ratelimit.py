import pytest
from django.test import override_settings

from apps.quests.services.providers import ratelimit
from apps.quests.services.providers.ratelimit import (
    MemoryRateLimiter,
    RateLimitDecision,
    RedisRateLimiter,
    token_bucket_allow,
)


class _Clock:
    def __init__(self, start=0.0):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class _FakeRedis:
    """Records ``eval`` calls and returns scripted responses."""

    def __init__(self, responses):
        self.calls = []
        self.responses = list(responses)

    def eval(self, script, numkeys, *args):
        self.calls.append((script, numkeys, args))
        return self.responses.pop(0)


class TestTokenBucketAllow:
    def test_allows_when_tokens_available(self):
        allowed, retry_after, tokens, _last = token_bucket_allow(
            5, 0, 0, refill_per_second=1, capacity=5
        )
        assert allowed is True
        assert retry_after == 0.0
        assert tokens == 4

    def test_denies_and_reports_retry_after(self):
        allowed, retry_after, tokens, _last = token_bucket_allow(
            0, 0, 0, refill_per_second=2, capacity=5
        )
        assert allowed is False
        assert retry_after == pytest.approx(0.5)
        assert tokens == 0

    def test_caps_tokens_at_capacity(self):
        allowed, _retry_after, tokens, _last = token_bucket_allow(
            3, 0, 100, refill_per_second=1, capacity=5
        )
        assert allowed is True
        assert tokens == 4  # min(capacity, 3 + 100) - 1

    def test_disabled_always_allows(self):
        assert token_bucket_allow(0, 0, 0, refill_per_second=0, capacity=0)[0] is True


class TestMemoryRateLimiter:
    def test_allows_up_to_capacity(self):
        limiter = MemoryRateLimiter(refill_per_second=1, capacity=3)
        decisions = [limiter.acquire("x") for _ in range(3)]
        assert all(d.allowed for d in decisions)

    def test_denies_beyond_capacity(self):
        clock = _Clock()
        limiter = MemoryRateLimiter(refill_per_second=1, capacity=2, clock=clock)
        assert limiter.acquire("x").allowed
        assert limiter.acquire("x").allowed
        denied = limiter.acquire("x")
        assert denied.allowed is False
        assert denied.retry_after == pytest.approx(1.0)

    def test_refills_over_time(self):
        clock = _Clock()
        limiter = MemoryRateLimiter(refill_per_second=1, capacity=1, clock=clock)
        assert limiter.acquire("x").allowed
        assert limiter.acquire("x").allowed is False
        clock.advance(1.0)
        assert limiter.acquire("x").allowed

    def test_tracks_buckets_independently(self):
        limiter = MemoryRateLimiter(refill_per_second=1, capacity=1)
        assert limiter.acquire("a").allowed
        assert limiter.acquire("b").allowed


class TestRedisRateLimiter:
    def test_maps_lua_result(self):
        fake = _FakeRedis([[1, 0], [0, 2.5]])
        limiter = RedisRateLimiter(
            fake, prefix="tts:rl", refill_per_second=1, capacity=5
        )
        assert limiter.acquire("qwen") == RateLimitDecision(True, 0.0)
        assert limiter.acquire("qwen") == RateLimitDecision(False, 2.5)

    def test_passes_key_and_bucket_params(self):
        fake = _FakeRedis([[1, 0]])
        limiter = RedisRateLimiter(
            fake, prefix="tts:rl", refill_per_second=3, capacity=180
        )
        limiter.acquire("qwen")
        _script, numkeys, args = fake.calls[0]
        assert numkeys == 1
        assert args[0] == "tts:rl:qwen"
        assert args[2] == 3
        assert args[3] == 180


class TestGetTtsRateLimiter:
    @override_settings(TTS_RATE_LIMIT_ENABLED=False)
    def test_returns_none_when_disabled(self):
        assert ratelimit.get_tts_rate_limiter("qwen") is None

    @override_settings(TTS_RATE_LIMIT_ENABLED=True, TTS_RATE_LIMIT_BACKEND="memory")
    def test_returns_memory_limiter_for_qwen(self):
        limiter = ratelimit.get_tts_rate_limiter("qwen")
        assert isinstance(limiter, MemoryRateLimiter)
        assert limiter._capacity == 180

    @override_settings(TTS_RATE_LIMIT_ENABLED=True, TTS_RATE_LIMIT_BACKEND="memory")
    def test_returns_memory_limiter_for_gemini(self):
        limiter = ratelimit.get_tts_rate_limiter("gemini")
        assert isinstance(limiter, MemoryRateLimiter)
        assert limiter._capacity == 100

    @override_settings(TTS_RATE_LIMIT_ENABLED=True, TTS_RATE_LIMIT_BACKEND="memory")
    def test_returns_memory_limiter_for_openrouter(self):
        limiter = ratelimit.get_tts_rate_limiter("openrouter")
        assert isinstance(limiter, MemoryRateLimiter)
        assert limiter._capacity == 180
        assert limiter._refill_per_second == 3

    @override_settings(
        TTS_RATE_LIMIT_ENABLED=True,
        TTS_RATE_LIMIT_BACKEND="memory",
        TTS_OPENROUTER_RATE_LIMIT=0,
    )
    def test_returns_none_when_openrouter_limit_is_zero(self):
        assert ratelimit.get_tts_rate_limiter("openrouter") is None

    @override_settings(
        TTS_RATE_LIMIT_ENABLED=True,
        TTS_RATE_LIMIT_BACKEND="memory",
        TTS_QWEN_RATE_LIMIT=0,
    )
    def test_returns_none_when_provider_limit_is_zero(self):
        assert ratelimit.get_tts_rate_limiter("qwen") is None

    @override_settings(TTS_RATE_LIMIT_ENABLED=True, TTS_RATE_LIMIT_BACKEND="memory")
    def test_returns_none_for_unknown_provider(self):
        assert ratelimit.get_tts_rate_limiter("mock") is None
