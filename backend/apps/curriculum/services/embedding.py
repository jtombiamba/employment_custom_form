"""Embedding facade for the curriculum corpus."""

from apps.quests.services.providers import get_provider


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed ``texts`` through the configured embedding provider."""
    if not texts:
        return []
    return get_provider("embedding").embed(texts)
