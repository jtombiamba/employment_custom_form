"""Embedding facade for the curriculum corpus."""

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

from apps.quests.services.providers import get_provider, provider_name

_QWEN_REQUIRED_ENV = ("QWEN_API_KEY", "QWEN_EMBEDDING_MODEL", "QWEN_EMBEDDING_BASE_URL")


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed ``texts`` through the configured embedding provider."""
    if not texts:
        return []
    return get_provider("embedding").embed(texts)


def validate_embedding_config() -> None:
    """Raise :class:`ImproperlyConfigured` when the embedding provider is unusable.

    Fails fast with an actionable message (instead of a confusing 404 mid-ingest
    or mid-retrieval) when the required environment variables are missing.
    """
    name = provider_name("embedding")
    if name == "mock":
        return
    if name == "qwen":
        missing = [
            variable
            for variable in _QWEN_REQUIRED_ENV
            if not getattr(settings, variable, "")
        ]
        if missing:
            raise ImproperlyConfigured(
                "Variables manquantes pour l'embedding Qwen : " + ", ".join(missing)
            )
        return
    raise ImproperlyConfigured(f"Fournisseur d'embedding inconnu : {name}")
