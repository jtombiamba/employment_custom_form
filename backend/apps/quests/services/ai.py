"""Provider-agnostic AI quest generation facade."""

import logging
import time

from apps.quests.services.providers import get_provider, provider_name
from apps.quests.services.providers.base import QuestGenerationError

__all__ = ["QuestGenerationError", "generate_challenges"]

logger = logging.getLogger(__name__)


def generate_challenges(*, grade, subject, topic, count):
    provider = provider_name("text")
    logger.info(
        "AI text request provider=%s grade=%s subject=%s topic=%s count=%s",
        provider,
        grade,
        subject,
        topic,
        count,
    )
    start = time.monotonic()
    try:
        challenges = get_provider("text").generate_challenges(
            grade=grade, subject=subject, topic=topic, count=count
        )
    except QuestGenerationError:
        logger.exception(
            "AI text request failed provider=%s grade=%s subject=%s topic=%s count=%s",
            provider,
            grade,
            subject,
            topic,
            count,
        )
        raise
    duration_ms = (time.monotonic() - start) * 1000
    logger.info(
        "AI text request succeeded provider=%s challenges=%s duration_ms=%.0f",
        provider,
        len(challenges),
        duration_ms,
    )
    return challenges
