"""Provider-agnostic AI quest generation facade."""

from .providers import get_provider
from .providers.base import QuestGenerationError

__all__ = ["QuestGenerationError", "generate_challenges"]


def generate_challenges(*, grade, subject, topic, count):
    return get_provider("text").generate_challenges(
        grade=grade, subject=subject, topic=topic, count=count
    )
