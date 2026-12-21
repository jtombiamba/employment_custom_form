"""Provider-agnostic text-to-speech (narration) facade."""

import logging
import time

from django.conf import settings

from apps.quests.services.providers import get_provider, provider_name
from apps.quests.services.providers.base import (
    CircuitOpenError,
    TTSRateLimited,
    TTSSynthesisError,
    TTSUnavailable,
)
from apps.quests.services.providers.breaker import get_breaker
from apps.quests.services.providers.ratelimit import get_tts_rate_limiter
from apps.quests.services.transcoding import wav_to_mp3
from apps.quests.services.usage import Usage, tts_usage

__all__ = ["TTSSynthesisError", "TTSUnavailable", "synthesize", "tts_available"]

logger = logging.getLogger(__name__)


def tts_available() -> bool:
    """Return True when a real TTS provider is configured (not mock)."""
    return provider_name("tts") != "mock"


def _throttle(provider: str) -> None:
    """Apply provider backpressure before synthesis.

    Sleeps through brief throttles and defers (via :class:`TTSRateLimited`) when
    the wait would exceed ``TTS_RATE_LIMIT_MAX_SLEEP_SECONDS`` so the durable
    job is rescheduled rather than a worker being blocked.
    """
    limiter = get_tts_rate_limiter(provider)
    if limiter is None:
        return
    decision = limiter.acquire(provider)
    if decision.allowed:
        return
    if decision.retry_after <= settings.TTS_RATE_LIMIT_MAX_SLEEP_SECONDS:
        logger.info(
            "AI tts rate limited provider=%s retry_after=%.2f (sleeping)",
            provider,
            decision.retry_after,
        )
        time.sleep(decision.retry_after)
        return
    logger.warning(
        "AI tts rate limited provider=%s retry_after=%.2f (deferring)",
        provider,
        decision.retry_after,
    )
    raise TTSRateLimited("TTS rate limit reached", retry_after=decision.retry_after)


def synthesize(text: str) -> tuple[bytes, Usage]:
    """Synthesize ``text`` and return ``(audio_bytes, usage)``."""
    provider = provider_name("tts")
    if not tts_available():
        logger.info(
            "AI tts skipped provider=%s text_length=%s (TTS unavailable/mock)",
            provider,
            len(text),
        )
        raise TTSUnavailable("TTS indisponible (mode mock)")
    logger.info("AI tts request provider=%s text_length=%s", provider, len(text))
    _throttle(provider)
    start = time.monotonic()
    try:
        breaker = get_breaker("tts", provider)
        if breaker is None:
            audio = get_provider("tts").synthesize(text)
        else:
            audio = breaker.call(get_provider("tts").synthesize, text)
        audio = wav_to_mp3(audio)
    except CircuitOpenError as exc:
        logger.warning("AI tts request blocked by open circuit provider=%s", provider)
        if settings.AI_CIRCUIT_OPEN_ACTION_TTS == "skip":
            raise TTSUnavailable("TTS indisponible (circuit ouvert)") from exc
        raise TTSSynthesisError("TTS indisponible (circuit ouvert)") from exc
    except TTSSynthesisError:
        logger.error(
            "AI tts request failed provider=%s text_length=%s",
            provider,
            len(text),
        )
        raise
    duration_ms = (time.monotonic() - start) * 1000
    usage = tts_usage(text)
    logger.info(
        "AI tts request succeeded provider=%s audio_bytes=%s tokens=%s duration_ms=%.0f",
        provider,
        len(audio),
        usage.total_tokens,
        duration_ms,
    )
    return audio, usage
