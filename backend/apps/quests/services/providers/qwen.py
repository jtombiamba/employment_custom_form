"""Alibaba Cloud DashScope (OpenAI-compatible) providers via the OpenAI SDK."""

import base64
import json
import logging
import time
from collections.abc import Callable
from typing import Any

import httpx
import openai
from django.conf import settings
from openai._legacy_response import HttpxBinaryResponseContent

from apps.quests.services.providers._clients import (
    qwen_client,
    qwen_embedding_client,
    qwen_tts_client,
    qwen_vision_client,
)
from apps.quests.services.providers.base import (
    TEXT_SYSTEM_PROMPT,
    EmbeddingError,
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

# DashScope's international gateway intermittently returns a misleading 400
# ``Invalid voice`` under rate-limit pressure (even for a valid voice), so it
# is retried with a short backoff before surfacing as a failure.
_TTS_MAX_ATTEMPTS = 4
_TTS_RETRY_BACKOFF_SECONDS = 0.5
_TTS_INVALID_VOICE_MARKER = "Invalid voice"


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


class QwenTextProvider:
    def __init__(self, client: Any = None) -> None:
        self._client = client or qwen_client()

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
            provider="qwen", capability="text", model=settings.QWEN_MODEL
        ) as span:
            try:
                response = self._client.chat.completions.create(
                    model=settings.QWEN_MODEL,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    response_format={"type": "json_object"},
                )
            except openai.OpenAIError as exc:
                _log_api_error("qwen", "text", exc)
                raise QuestGenerationError(
                    f"Qwen API error: {exc}",
                    status_code=getattr(exc, "status_code", None),
                ) from exc
            duration_ms = (time.monotonic() - start) * 1000
            usage = getattr(response, "usage", None)
            prompt_tokens = getattr(usage, "prompt_tokens", 0) or 0
            completion_tokens = getattr(usage, "completion_tokens", 0) or 0
            span.set_attribute("ai.prompt_tokens", prompt_tokens)
            span.set_attribute("ai.completion_tokens", completion_tokens)
            logger.info(
                "AI text call model=%s provider=qwen duration_ms=%.0f prompt_tokens=%s completion_tokens=%s",
                settings.QWEN_MODEL,
                duration_ms,
                prompt_tokens,
                completion_tokens,
            )
            content = response.choices[0].message.content
            return GenerationResult(
                challenges=json.loads(content)["challenges"],
                usage=Usage(
                    prompt_tokens=prompt_tokens, completion_tokens=completion_tokens
                ),
                provider="qwen",
            )


class QwenEmbeddingProvider:
    def __init__(self, client: Any = None) -> None:
        self._client = client or qwen_embedding_client()

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not settings.QWEN_API_KEY:
            raise EmbeddingError("QWEN_API_KEY n'est pas configuré.")
        if not settings.QWEN_EMBEDDING_MODEL:
            raise EmbeddingError("QWEN_EMBEDDING_MODEL n'est pas configuré.")
        if not settings.QWEN_EMBEDDING_BASE_URL:
            raise EmbeddingError("QWEN_EMBEDDING_BASE_URL n'est pas configuré.")
        start = time.monotonic()
        with ai_call(
            provider="qwen",
            capability="embedding",
            model=settings.QWEN_EMBEDDING_MODEL,
        ) as span:
            try:
                response = self._client.embeddings.create(
                    model=settings.QWEN_EMBEDDING_MODEL, input=texts
                )
            except openai.OpenAIError as exc:
                _log_api_error("qwen", "embedding", exc)
                raise EmbeddingError(
                    f"Qwen API error: {exc}",
                    status_code=getattr(exc, "status_code", None),
                ) from exc
            duration_ms = (time.monotonic() - start) * 1000
            vectors = [item.embedding for item in response.data]
            span.set_attribute("ai.texts", len(texts))
            span.set_attribute("ai.dims", len(vectors[0]) if vectors else 0)
            logger.info(
                "AI embedding call model=%s provider=qwen duration_ms=%.0f texts=%s dims=%s",
                settings.QWEN_EMBEDDING_MODEL,
                duration_ms,
                len(texts),
                len(vectors[0]) if vectors else 0,
            )
            return vectors


class QwenVisionProvider:
    def __init__(self, client: Any = None) -> None:
        self._client = client or qwen_vision_client()

    def recognize(
        self, image_bytes: bytes, *, recognition_mode: str, expected_answer: str
    ) -> RecognitionResult:
        image_b64 = base64.b64encode(image_bytes).decode()
        prompt = _RECOGNITION_PROMPT.format(recognition_mode=recognition_mode)
        start = time.monotonic()

        with ai_call(
            provider="qwen", capability="vision", model=settings.QWEN_VL_MODEL
        ) as span:
            try:
                response = self._client.chat.completions.create(
                    model=settings.QWEN_VL_MODEL,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/png;base64,{image_b64}"
                                    },
                                },
                            ],
                        }
                    ],
                )
            except openai.OpenAIError as exc:
                _log_api_error("qwen", "vision", exc)
                raise HandwritingRecognitionError(
                    f"Qwen API error: {exc}",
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
                "AI vision call model=%s provider=qwen duration_ms=%.0f prompt_tokens=%s completion_tokens=%s",
                settings.QWEN_VL_MODEL,
                duration_ms,
                getattr(usage, "prompt_tokens", None),
                getattr(usage, "completion_tokens", None),
            )
            transcribed = response.choices[0].message.content.strip()
            return {
                "transcribed_text": transcribed,
                "confidence": 1.0,
            }


def _download_audio(url: str) -> bytes:
    """Fetch a signed audio URL and return its bytes."""
    response = httpx.get(url, follow_redirects=True)
    response.raise_for_status()
    return response.content


def _is_transient_invalid_voice(exc: Exception) -> bool:
    """Return True for DashScope's misleading 400 ``Invalid voice`` under load."""
    return getattr(
        exc, "status_code", None
    ) == 400 and _TTS_INVALID_VOICE_MARKER in str(exc)


class QwenTTSProvider:
    def __init__(
        self, client: Any = None, downloader: Callable[[str], bytes] | None = None
    ) -> None:
        self._client = client or qwen_tts_client()
        self._downloader = downloader or _download_audio

    def synthesize(self, text: str) -> bytes:
        start = time.monotonic()
        with ai_call(
            provider="qwen", capability="tts", model=settings.QWEN_TTS_MODEL
        ) as span:
            attempt = 0
            while True:
                attempt += 1
                try:
                    response = self._client.post(
                        "/services/aigc/multimodal-generation/generation",
                        body={
                            "model": settings.QWEN_TTS_MODEL,
                            "input": {
                                "text": text,
                                "voice": settings.QWEN_TTS_VOICE,
                                "language_type": settings.QWEN_TTS_LANGUAGE,
                            },
                            "parameters": {"rate": settings.QWEN_TTS_RATE},
                        },
                        cast_to=HttpxBinaryResponseContent,
                    )
                    data = response.json()
                    audio_url = data["output"]["audio"]["url"]
                    audio = self._downloader(audio_url)
                    break
                except openai.OpenAIError as exc:
                    if _is_transient_invalid_voice(exc) and attempt < _TTS_MAX_ATTEMPTS:
                        delay = _TTS_RETRY_BACKOFF_SECONDS * (2 ** (attempt - 1))
                        logger.warning(
                            "AI tts transient invalid-voice error provider=qwen "
                            "attempt=%d retry_in=%.2fs",
                            attempt,
                            delay,
                        )
                        time.sleep(delay)
                        continue
                    _log_api_error("qwen", "tts", exc)
                    raise TTSSynthesisError(
                        f"Qwen TTS error: {exc}",
                        status_code=getattr(exc, "status_code", None),
                    ) from exc
                except Exception as exc:
                    logger.exception(
                        "AI tts unexpected error provider=qwen type=%s",
                        type(exc).__name__,
                    )
                    raise TTSSynthesisError(f"Qwen TTS error: {exc}") from exc
            duration_ms = (time.monotonic() - start) * 1000
            span.set_attribute("ai.audio_bytes", len(audio))
            logger.info(
                "AI tts call model=%s provider=qwen duration_ms=%.0f audio_bytes=%s",
                settings.QWEN_TTS_MODEL,
                duration_ms,
                len(audio),
            )
            return audio
