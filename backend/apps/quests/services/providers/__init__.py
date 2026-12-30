"""Provider registry and dependency injection for AI capabilities.

Each capability (``text``, ``vision``, ``tts``) can be pointed at a different
provider via the ``AI_*_PROVIDER`` settings, falling back to the legacy
``AI_PROVIDER`` switch. ``AI_MOCK=True`` forces every capability to ``mock``.
"""

import logging
from typing import Any

from django.conf import settings

from apps.quests.services.providers.gemini import (
    GeminiTextProvider,
    GeminiTTSProvider,
    GeminiVisionProvider,
)
from apps.quests.services.providers.mock import (
    MockEmbeddingProvider,
    MockTextProvider,
    MockTTSProvider,
    MockVisionProvider,
)
from apps.quests.services.providers.openrouter import OpenRouterTTSProvider
from apps.quests.services.providers.qwen import (
    QwenEmbeddingProvider,
    QwenTextProvider,
    QwenTTSProvider,
    QwenVisionProvider,
)

logger = logging.getLogger(__name__)

_REGISTRY = {
    ("text", "mock"): MockTextProvider,
    ("text", "qwen"): QwenTextProvider,
    ("text", "gemini"): GeminiTextProvider,
    ("embedding", "mock"): MockEmbeddingProvider,
    ("embedding", "qwen"): QwenEmbeddingProvider,
    ("vision", "mock"): MockVisionProvider,
    ("vision", "qwen"): QwenVisionProvider,
    ("vision", "gemini"): GeminiVisionProvider,
    ("tts", "mock"): MockTTSProvider,
    ("tts", "qwen"): QwenTTSProvider,
    ("tts", "gemini"): GeminiTTSProvider,
    ("tts", "openrouter"): OpenRouterTTSProvider,
}


def provider_name(capability: str) -> str:
    """Resolve the configured provider name for ``capability``."""
    env_key = f"AI_{capability.upper()}_PROVIDER"
    legacy = getattr(settings, "AI_PROVIDER", "mock")
    name = getattr(settings, env_key, "") or legacy or "mock"
    if getattr(settings, "AI_MOCK", True):
        return "mock"
    return name


def get_provider(capability: str) -> Any:
    """Return an instance of the configured provider for ``capability``.

    ``capability`` is one of ``"text"``, ``"embedding"``, ``"vision"``, ``"tts"``.
    """
    name = provider_name(capability)
    provider_cls = _REGISTRY.get((capability, name))
    if provider_cls is None:
        raise ValueError(f"Fournisseur d'IA inconnu pour {capability}: {name}")
    logger.info("Resolved AI provider capability=%s provider=%s", capability, name)
    return provider_cls()
