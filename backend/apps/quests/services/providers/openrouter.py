"""OpenRouter providers (OpenAI-compatible gateway).

TTS goes through OpenRouter's Text-to-Speech API, which proxies Google's
Gemini TTS models (and others) behind a single OpenAI-style endpoint. This
lets the app ride OpenRouter's aggregate provider quota instead of being capped
by a single Google AI Studio project tier.
"""

import logging
import time
from typing import Any

import httpx
from django.conf import settings

from apps.aisettings.services.resolver import resolve_model
from apps.quests.services.providers.base import TTSSynthesisError
from apps.quests.services.providers.tracing import ai_call
from apps.quests.services.transcoding import pcm_to_wav

logger = logging.getLogger(__name__)

_OPENROUTER_TTS_TIMEOUT = httpx.Timeout(60.0, connect=10.0)

# OpenRouter is fired in bursts (narration + hint per challenge) and its 429/502
# responses are transient under provider pressure, so the provider retries with
# a short exponential backoff. Mirrors the Qwen/Gemini TTS retry policies.
_TTS_MAX_ATTEMPTS = 4
_TTS_RETRY_BACKOFF_SECONDS = 0.5
_TTS_TRANSIENT_STATUS = {429, 502}

# Gemini TTS audio is 24 kHz mono; used to wrap headerless PCM when the gateway
# returns raw samples instead of a container.
_DEFAULT_SAMPLE_RATE = 24000
_DEFAULT_CHANNELS = 1

_openrouter_tts_client: httpx.Client | None = None


def _get_tts_client() -> httpx.Client:
    """Return a cached :class:`httpx.Client` for OpenRouter TTS requests."""
    global _openrouter_tts_client
    if _openrouter_tts_client is None:
        _openrouter_tts_client = httpx.Client(timeout=_OPENROUTER_TTS_TIMEOUT)
    return _openrouter_tts_client


def _is_transient_status(status_code: int) -> bool:
    """Return True for rate-limit (429), upstream (502) and server (5xx) codes."""
    return status_code >= 500 or status_code in _TTS_TRANSIENT_STATUS


def _retry_delay(attempt: int, response: httpx.Response | None = None) -> float:
    """Backoff for a failed TTS attempt, honoring ``Retry-After`` when present."""
    retry_after = (response.headers.get("Retry-After") if response else None) or ""
    if retry_after.strip().isdigit():
        return float(retry_after)
    return _TTS_RETRY_BACKOFF_SECONDS * (2 ** (attempt - 1))


def build_openrouter_tts_payload(
    *,
    text: str,
    model: str,
    voice: str,
    response_format: str,
    instructions: str,
    provider_options: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the OpenRouter TTS request body for single-speaker synthesis.

    ``instructions`` is forwarded upstream as Gemini's ``speech_metadata.style``;
    ``provider_options`` is merged into ``provider.options`` keyed by provider
    slug, so extra ``speech_metadata`` fields and generation config pass through.
    """
    payload: dict[str, Any] = {
        "model": model,
        "input": text,
        "response_format": response_format,
    }
    if voice:
        payload["voice"] = voice
    if instructions:
        payload["instructions"] = instructions
    if provider_options:
        payload["provider"] = {"options": provider_options}
    return payload


class OpenRouterTTSProvider:
    def __init__(self, client: Any = None) -> None:
        self._client = client or _get_tts_client()

    def synthesize(self, text: str) -> bytes:
        start = time.monotonic()
        model = resolve_model("tts", "openrouter")
        with ai_call(
            provider="openrouter",
            capability="tts",
            model=model,
        ) as span:
            attempt = 0
            while True:
                attempt += 1
                try:
                    response = self._client.post(
                        f"{settings.OPENROUTER_BASE_URL}/audio/speech",
                        headers={
                            "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                            "Content-Type": "application/json",
                        },
                        json=build_openrouter_tts_payload(
                            text=text,
                            model=model,
                            voice=settings.OPENROUTER_TTS_VOICE,
                            response_format=settings.OPENROUTER_TTS_FORMAT,
                            instructions=settings.OPENROUTER_TTS_INSTRUCTIONS,
                            provider_options=settings.OPENROUTER_TTS_PROVIDER_OPTIONS,
                        ),
                    )
                    response.raise_for_status()
                    audio = response.content
                    break
                except httpx.HTTPStatusError as exc:
                    status_code = exc.response.status_code
                    if (
                        _is_transient_status(status_code)
                        and attempt < _TTS_MAX_ATTEMPTS
                    ):
                        delay = _retry_delay(attempt, exc.response)
                        logger.warning(
                            "AI tts transient error provider=openrouter status_code=%s "
                            "attempt=%d retry_in=%.2fs",
                            status_code,
                            attempt,
                            delay,
                        )
                        time.sleep(delay)
                        continue
                    logger.error(
                        "AI API HTTP error provider=openrouter capability=tts "
                        "status_code=%s message=%s",
                        status_code,
                        exc,
                    )
                    raise TTSSynthesisError(
                        f"OpenRouter TTS error (status {status_code}): {exc}",
                        status_code=status_code,
                    ) from exc
                except httpx.HTTPError as exc:
                    if attempt < _TTS_MAX_ATTEMPTS:
                        delay = _retry_delay(attempt)
                        logger.warning(
                            "AI tts transient error provider=openrouter type=%s "
                            "attempt=%d retry_in=%.2fs",
                            type(exc).__name__,
                            attempt,
                            delay,
                        )
                        time.sleep(delay)
                        continue
                    logger.error(
                        "AI API HTTP error provider=openrouter capability=tts type=%s message=%s",
                        type(exc).__name__,
                        exc,
                    )
                    raise TTSSynthesisError(f"OpenRouter TTS error: {exc}") from exc
                except Exception as exc:
                    logger.exception(
                        "AI tts unexpected error provider=openrouter type=%s",
                        type(exc).__name__,
                    )
                    raise TTSSynthesisError(f"OpenRouter TTS error: {exc}") from exc

            if not audio.startswith(b"RIFF"):
                audio = pcm_to_wav(audio, _DEFAULT_SAMPLE_RATE, _DEFAULT_CHANNELS)
            duration_ms = (time.monotonic() - start) * 1000
            span.set_attribute("ai.audio_bytes", len(audio))
            logger.info(
                "AI tts call model=%s provider=openrouter duration_ms=%.0f audio_bytes=%s",
                model,
                duration_ms,
                len(audio),
            )
            return audio
