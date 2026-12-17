"""Provider-agnostic AI quest generation facade."""

import logging
import time

from apps.quests.services.providers import get_provider, provider_name
from apps.quests.services.providers.base import CircuitOpenError, QuestGenerationError
from apps.quests.services.providers.breaker import get_breaker
from apps.quests.types import ChallengeDict

__all__ = ["QuestGenerationError", "generate_challenges"]

logger = logging.getLogger(__name__)


def generate_challenges(
    *, grade: str, subject: str, topic: str, count: int
) -> list[ChallengeDict]:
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
        breaker = get_breaker("text", provider)
        if breaker is None:
            challenges = get_provider("text").generate_challenges(
                grade=grade, subject=subject, topic=topic, count=count
            )
        else:
            challenges = breaker.call(
                get_provider("text").generate_challenges,
                grade=grade,
                subject=subject,
                topic=topic,
                count=count,
            )
    except CircuitOpenError as exc:
        logger.warning("AI text request blocked by open circuit provider=%s", provider)
        raise QuestGenerationError("Service d'IA temporairement indisponible.") from exc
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
