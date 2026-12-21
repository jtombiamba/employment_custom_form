"""Google Gemini providers.

Text and vision go through the OpenAI SDK compatibility layer; TTS uses the
native REST API (``x-goog-api-key``) since Gemini TTS is not exposed via the
OpenAI-compatible endpoint.
"""

import base64
import io
import json
import logging
import re
import time
import wave
from typing import Any

import httpx
import openai
from django.conf import settings

from apps.quests.services.providers._clients import gemini_client, gemini_vision_client
from apps.quests.services.providers.base import (
    TEXT_SYSTEM_PROMPT,
    HandwritingRecognitionError,
    QuestGenerationError,
    TTSSynthesisError,
    build_text_user_prompt,
)
from apps.quests.services.providers.tracing import ai_call
from apps.quests.services.usage import GenerationResult, Usage
from apps.quests.types import RecognitionResult

logger = logging.getLogger(__name__)

_RECOGNITION_PROMPT = (
    "Tu es un outil de reconnaissance d'écriture manuscrite pour enfants. "
    "Transcris exactement ce qui est écrit sur l'image, sans rien ajouter. "
    "Mode de reconnaissance : {recognition_mode}."
)


def _log_api_error(provider: str, capability: str, exc: Exception) -> None:
    """Log HTTP-level details of an OpenAI SDK error at ERROR level."""
    logger.error(
        "AI API HTTP error provider=%s capability=%s type=%s status_code=%s request_id=%s message=%s",
        provider,
        capability,
        type(exc).__name__,
        getattr(exc, "status_code", None),
        getattr(exc, "request_id", None),
        exc,
    )


_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)
_TRAILING_COMMA_RE = re.compile(r",\s*([}\]])")


def _repair_json(text: str) -> str:
    """Remove trailing commas (the most common LLM JSON mistake)."""
    return _TRAILING_COMMA_RE.sub(r"\1", text)


def _parse_challenges(content: str) -> list[dict[str, Any]]:
    """Extract the ``challenges`` list from a Gemini JSON response.

    Gemini sometimes wraps the JSON in Markdown code fences or emits invalid
    JSON (e.g. trailing commas), so we strip fences, extract the outermost
    object, and fall back to a repaired decode before giving up.
    """
    text = content.strip()
    fence = _CODE_FENCE_RE.search(text)
    if fence:
        text = fence.group(1).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end <= start:
        raise QuestGenerationError("Réponse Gemini invalide (aucun JSON retourné)")
    candidates = [text[start : end + 1]]
    repaired = _repair_json(candidates[0])
    if repaired != candidates[0]:
        candidates.append(repaired)
    for candidate in candidates:
        try:
            data = json.loads(candidate)
            break
        except json.JSONDecodeError:
            continue
    else:
        logger.error("Gemini returned unparseable JSON content=%r", content[:500])
        raise QuestGenerationError("Réponse Gemini invalide (JSON malformé)")
    if not isinstance(data, dict) or "challenges" not in data:
        raise QuestGenerationError(
            "Réponse Gemini invalide (clé « challenges » manquante)"
        )
    return data["challenges"]


class GeminiTextProvider:
    def __init__(self, client: Any = None) -> None:
        self._client = client or gemini_client()

    def generate_challenges(
        self,
        *,
        grade: str,
        subject: str,
        topic: str,
        count: int,
        context: list[str] | None = None,
    ) -> GenerationResult:
        system_prompt = TEXT_SYSTEM_PROMPT.format(grade=grade, subject=subject)
        user_prompt = build_text_user_prompt(count, topic, context)
        start = time.monotonic()

        with ai_call(
            provider="gemini", capability="text", model=settings.GEMINI_MODEL
        ) as span:
            try:
                response = self._client.chat.completions.create(
                    model=settings.GEMINI_MODEL,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    response_format={"type": "json_object"},
                )
            except openai.OpenAIError as exc:
                _log_api_error("gemini", "text", exc)
                raise QuestGenerationError(
                    f"Gemini API error: {exc}",
                    status_code=getattr(exc, "status_code", None),
                ) from exc
            duration_ms = (time.monotonic() - start) * 1000
            usage = getattr(response, "usage", None)
            prompt_tokens = getattr(usage, "prompt_tokens", 0) or 0
            completion_tokens = getattr(usage, "completion_tokens", 0) or 0
            span.set_attribute("ai.prompt_tokens", prompt_tokens)
            span.set_attribute("ai.completion_tokens", completion_tokens)
            logger.info(
                "AI text call model=%s provider=gemini duration_ms=%.0f prompt_tokens=%s completion_tokens=%s",
                settings.GEMINI_MODEL,
                duration_ms,
                prompt_tokens,
                completion_tokens,
            )
            content = response.choices[0].message.content
            return GenerationResult(
                challenges=_parse_challenges(content),
                usage=Usage(
                    prompt_tokens=prompt_tokens, completion_tokens=completion_tokens
                ),
                provider="gemini",
            )


class GeminiVisionProvider:
    def __init__(self, client: Any = None) -> None:
        self._client = client or gemini_vision_client()

    def recognize(
        self, image_bytes: bytes, *, recognition_mode: str, expected_answer: str
    ) -> RecognitionResult:
        image_b64 = base64.b64encode(image_bytes).decode()
        prompt = _RECOGNITION_PROMPT.format(recognition_mode=recognition_mode)
        start = time.monotonic()

        with ai_call(
            provider="gemini", capability="vision", model=settings.GEMINI_VL_MODEL
        ) as span:
            try:
                response = self._client.chat.completions.create(
                    model=settings.GEMINI_VL_MODEL,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/png;base64,{image_b64}"
                                    },
                                },
                                {"type": "text", "text": prompt},
                            ],
                        }
                    ],
                )
            except openai.OpenAIError as exc:
                _log_api_error("gemini", "vision", exc)
                raise HandwritingRecognitionError(
                    f"Gemini API error: {exc}",
                    status_code=getattr(exc, "status_code", None),
                ) from exc
            duration_ms = (time.monotonic() - start) * 1000
            usage = getattr(response, "usage", None)
            span.set_attribute(
                "ai.prompt_tokens", getattr(usage, "prompt_tokens", None)
            )
            span.set_attribute(
                "ai.completion_tokens", getattr(usage, "completion_tokens", None)
            )
            logger.info(
                "AI vision call model=%s provider=gemini duration_ms=%.0f prompt_tokens=%s completion_tokens=%s",
                settings.GEMINI_VL_MODEL,
                duration_ms,
                getattr(usage, "prompt_tokens", None),
                getattr(usage, "completion_tokens", None),
            )
            transcribed = response.choices[0].message.content.strip()
            return {
                "transcribed_text": transcribed,
                "confidence": 1.0,
            }


_GEMINI_TTS_TIMEOUT = httpx.Timeout(60.0, connect=10.0)

# Gemini TTS is fired in bursts (narration + hint per challenge) and its native
# REST endpoint occasionally returns 429 under rate-limit pressure, so the
# provider retries transient failures with a short exponential backoff before
# surfacing as an error. Mirrors the Qwen TTS retry policy.
_TTS_MAX_ATTEMPTS = 4
_TTS_RETRY_BACKOFF_SECONDS = 0.5
_GEMINI_TTS_TRANSIENT_STATUS = {429}

_gemini_tts_client: httpx.Client | None = None


def _get_tts_client() -> httpx.Client:
    """Return a cached :class:`httpx.Client` for Gemini TTS requests."""
    global _gemini_tts_client
    if _gemini_tts_client is None:
        _gemini_tts_client = httpx.Client(timeout=_GEMINI_TTS_TIMEOUT)
    return _gemini_tts_client


def _is_transient_status(status_code: int) -> bool:
    """Return True for rate-limit (429) and server (5xx) status codes."""
    return status_code >= 500 or status_code in _GEMINI_TTS_TRANSIENT_STATUS


def _retry_delay(attempt: int, response: httpx.Response | None = None) -> float:
    """Backoff for a failed TTS attempt, honoring ``Retry-After`` when present."""
    retry_after = (response.headers.get("Retry-After") if response else None) or ""
    if retry_after.strip().isdigit():
        return float(retry_after)
    return _TTS_RETRY_BACKOFF_SECONDS * (2 ** (attempt - 1))


def _build_gemini_tts_payload(text: str) -> dict[str, Any]:
    """Build the ``interactions`` request body for single-speaker TTS."""
    content: dict[str, Any] = {"type": "text", "text": text}
    style = settings.GEMINI_TTS_STYLE
    if style:
        content["annotations"] = [
            {"type": "speech_metadata", "style": style},
        ]
    return {
        "model": settings.GEMINI_TTS_MODEL,
        "input": [
            {
                "type": "user_input",
                "content": [content],
            }
        ],
        "response_format": {"type": "audio"},
        "generation_config": {
            "speech_config": [{"voice": settings.GEMINI_TTS_VOICE}],
        },
    }


def _extract_gemini_audio(data: dict[str, Any]) -> tuple[bytes, int, int]:
    """Return ``(audio_bytes, sample_rate, channels)`` from a TTS response.

    ``gemini-3.8-*`` models return complete WAV (RIFF header); older preview
    models return headerless 16-bit linear PCM, which the caller wraps into
    WAV before transcoding.
    """
    for step in data.get("steps", []):
        if step.get("type") != "model_output":
            continue
        for part in step.get("content", []):
            if part.get("type") != "audio":
                continue
            encoded = part.get("data")
            if not encoded:
                continue
            return (
                base64.b64decode(encoded),
                int(part.get("sample_rate", 24000)),
                int(part.get("channels", 1)),
            )
    raise TTSSynthesisError("Gemini TTS : aucune donnée audio dans la réponse")


def _pcm_to_wav(pcm: bytes, sample_rate: int, channels: int) -> bytes:
    """Wrap headerless 16-bit linear PCM into a WAV container."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm)
    return buf.getvalue()


class GeminiTTSProvider:
    def __init__(self, client: Any = None) -> None:
        self._client = client or _get_tts_client()

    def synthesize(self, text: str) -> bytes:
        start = time.monotonic()
        with ai_call(
            provider="gemini", capability="tts", model=settings.GEMINI_TTS_MODEL
        ) as span:
            attempt = 0
            while True:
                attempt += 1
                try:
                    response = self._client.post(
                        f"{settings.GEMINI_BASE_URL}/interactions",
                        headers={
                            "x-goog-api-key": settings.GEMINI_API_KEY,
                            "Content-Type": "application/json",
                        },
                        json=_build_gemini_tts_payload(text),
                    )
                    response.raise_for_status()
                    data = response.json()
                    break
                except httpx.HTTPStatusError as exc:
                    status_code = exc.response.status_code
                    if (
                        _is_transient_status(status_code)
                        and attempt < _TTS_MAX_ATTEMPTS
                    ):
                        delay = _retry_delay(attempt, exc.response)
                        logger.warning(
                            "AI tts transient error provider=gemini status_code=%s "
                            "attempt=%d retry_in=%.2fs",
                            status_code,
                            attempt,
                            delay,
                        )
                        time.sleep(delay)
                        continue
                    logger.error(
                        "AI API HTTP error provider=gemini capability=tts status_code=%s message=%s",
                        status_code,
                        exc,
                    )
                    raise TTSSynthesisError(
                        f"Gemini TTS error (status {status_code}): {exc}",
                        status_code=status_code,
                    ) from exc
                except httpx.HTTPError as exc:
                    if attempt < _TTS_MAX_ATTEMPTS:
                        delay = _retry_delay(attempt)
                        logger.warning(
                            "AI tts transient error provider=gemini type=%s "
                            "attempt=%d retry_in=%.2fs",
                            type(exc).__name__,
                            attempt,
                            delay,
                        )
                        time.sleep(delay)
                        continue
                    logger.error(
                        "AI API HTTP error provider=gemini capability=tts type=%s message=%s",
                        type(exc).__name__,
                        exc,
                    )
                    raise TTSSynthesisError(f"Gemini TTS error: {exc}") from exc
                except Exception as exc:
                    logger.exception(
                        "AI tts unexpected error provider=gemini type=%s",
                        type(exc).__name__,
                    )
                    raise TTSSynthesisError(f"Gemini TTS error: {exc}") from exc

            audio, sample_rate, channels = _extract_gemini_audio(data)
            if not audio.startswith(b"RIFF"):
                audio = _pcm_to_wav(audio, sample_rate, channels)
            duration_ms = (time.monotonic() - start) * 1000
            span.set_attribute("ai.audio_bytes", len(audio))
            logger.info(
                "AI tts call model=%s provider=gemini duration_ms=%.0f audio_bytes=%s",
                settings.GEMINI_TTS_MODEL,
                duration_ms,
                len(audio),
            )
            return audio
