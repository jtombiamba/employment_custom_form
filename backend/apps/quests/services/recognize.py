"""Provider-agnostic handwriting recognition facade."""

import logging
import time

from apps.quests.services.providers import get_provider, provider_name
from apps.quests.services.providers.base import HandwritingRecognitionError

__all__ = ["HandwritingRecognitionError", "recognize"]

logger = logging.getLogger(__name__)


def recognize(image_bytes, *, recognition_mode, expected_answer):
    provider = provider_name("vision")
    size = len(image_bytes) if image_bytes else 0
    logger.info(
        "AI vision request provider=%s recognition_mode=%s image_bytes=%s",
        provider,
        recognition_mode,
        size,
    )
    start = time.monotonic()
    try:
        result = get_provider("vision").recognize(
            image_bytes,
            recognition_mode=recognition_mode,
            expected_answer=expected_answer,
        )
    except HandwritingRecognitionError:
        logger.exception(
            "AI vision request failed provider=%s recognition_mode=%s image_bytes=%s",
            provider,
            recognition_mode,
            size,
        )
        raise
    duration_ms = (time.monotonic() - start) * 1000
    logger.info(
        "AI vision request succeeded provider=%s duration_ms=%.0f confidence=%s",
        provider,
        duration_ms,
        result.get("confidence"),
    )
    return result
