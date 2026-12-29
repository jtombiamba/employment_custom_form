"""Provider-agnostic AI quest generation facade."""

import logging
import time

from django.conf import settings

from apps.curriculum.services.retrieval import retrieve_context
from apps.quests.services.providers import get_provider, provider_name
from apps.quests.services.providers.base import CircuitOpenError, QuestGenerationError
from apps.quests.services.providers.breaker import get_breaker
from apps.quests.services.usage import GenerationResult
from config.tracing import service_span

__all__ = ["QuestGenerationError", "generate_challenges"]

logger = logging.getLogger(__name__)


def generate_challenges(
    *, grade: str, subject: str, topic: str, count: int
) -> GenerationResult:
    provider = provider_name("text")
    logger.info(
        "AI text request provider=%s grade=%s subject=%s topic=%s count=%s",
        provider,
        grade,
        subject,
        topic,
        count,
    )
    with service_span(
        "service.generate_challenges",
        attributes={
            "service.provider": provider,
            "service.grade": grade,
            "service.subject": subject,
            "service.topic": topic,
            "service.count": count,
        },
    ) as span:
        context = _retrieve_context(provider, grade, subject, topic)
        start = time.monotonic()
        try:
            breaker = get_breaker("text", provider)
            if breaker is None:
                result = get_provider("text").generate_challenges(
                    grade=grade,
                    subject=subject,
                    topic=topic,
                    count=count,
                    context=context or None,
                )
            else:
                result = breaker.call(
                    get_provider("text").generate_challenges,
                    grade=grade,
                    subject=subject,
                    topic=topic,
                    count=count,
                    context=context or None,
                )
        except CircuitOpenError as exc:
            logger.warning(
                "AI text request blocked by open circuit provider=%s", provider
            )
            raise QuestGenerationError(
                "Service d'IA temporairement indisponible."
            ) from exc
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
        span.set_attribute("service.challenges", len(result.challenges))
        span.set_attribute("service.tokens", result.usage.total_tokens)
        logger.info(
            "AI text request succeeded provider=%s challenges=%s tokens=%s duration_ms=%.0f",
            provider,
            len(result.challenges),
            result.usage.total_tokens,
            duration_ms,
        )
        return result


def _retrieve_context(provider: str, grade: str, subject: str, topic: str) -> list[str]:
    """Retrieve curriculum context for the request, degrading to ``[]``.

    The mock provider is skipped (its embeddings are meaningless) and any
    retrieval failure is swallowed so RAG can never block generation.
    """
    if provider == "mock" or not getattr(settings, "AI_RAG_ENABLED", True):
        return []
    try:
        return retrieve_context(grade=grade, subject=subject, topic=topic)
    except Exception:
        logger.exception("RAG retrieval failed; generating without context")
        return []
