"""Provider-agnostic handwriting recognition facade."""

import logging
import time

from apps.quests.services.providers import get_provider, provider_name
from apps.quests.services.providers.base import (
    CircuitOpenError,
    HandwritingRecognitionError,
    VisionUnavailable,
)
from apps.quests.services.providers.breaker import get_breaker
from apps.quests.types import RecognitionResult
from config.tracing import service_span

__all__ = ["HandwritingRecognitionError", "recognize"]

logger = logging.getLogger(__name__)


def recognize(
    image_bytes: bytes, *, recognition_mode: str, expected_answer: str
) -> RecognitionResult:
    provider = provider_name("vision")
    size = len(image_bytes) if image_bytes else 0
    logger.info(
        "AI vision request provider=%s recognition_mode=%s image_bytes=%s",
        provider,
        recognition_mode,
        size,
    )
    with service_span(
        "service.recognize",
        attributes={
            "service.provider": provider,
            "service.recognition_mode": recognition_mode,
            "service.image_bytes": size,
        },
    ) as span:
        start = time.monotonic()
        try:
            breaker = get_breaker("vision", provider)
            if breaker is None:
                result = get_provider("vision").recognize(
                    image_bytes,
                    recognition_mode=recognition_mode,
                    expected_answer=expected_answer,
                )
            else:
                result = breaker.call(
                    get_provider("vision").recognize,
                    image_bytes,
                    recognition_mode=recognition_mode,
                    expected_answer=expected_answer,
                )
        except CircuitOpenError as exc:
            logger.warning(
                "AI vision request blocked by open circuit provider=%s", provider
            )
            raise VisionUnavailable(
                "Le service d'IA est temporairement indisponible. "
                "Tu peux passer cette question."
            ) from exc
        except HandwritingRecognitionError:
            logger.exception(
                "AI vision request failed provider=%s recognition_mode=%s image_bytes=%s",
                provider,
                recognition_mode,
                size,
            )
            raise
        duration_ms = (time.monotonic() - start) * 1000
        span.set_attribute("service.confidence", result.get("confidence"))
        logger.info(
            "AI vision request succeeded provider=%s duration_ms=%.0f confidence=%s",
            provider,
            duration_ms,
            result.get("confidence"),
        )
        return result
