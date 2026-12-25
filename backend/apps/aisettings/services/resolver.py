"""Resolve the active model for a (capability, provider) pair.

A runtime override stored in Redis (set from the admin) wins over the env-var
default. Reads are best-effort and cached in-process for a short TTL so a model
switch propagates within seconds without adding a Redis round-trip per call.
"""

import logging
import threading
import time

from django.conf import settings

from apps.aisettings.services.redis import get_runtime_store

logger = logging.getLogger(__name__)

# Maps (capability, provider) to the settings attribute holding the default model.
MODEL_DEFAULTS = {
    ("text", "qwen"): "QWEN_MODEL",
    ("text", "gemini"): "GEMINI_MODEL",
    ("vision", "qwen"): "QWEN_VL_MODEL",
    ("vision", "gemini"): "GEMINI_VL_MODEL",
    ("tts", "qwen"): "QWEN_TTS_MODEL",
    ("tts", "gemini"): "GEMINI_TTS_MODEL",
    ("tts", "openrouter"): "OPENROUTER_TTS_MODEL",
    ("embedding", "qwen"): "QWEN_EMBEDDING_MODEL",
}

# In-process cache: (capability, provider, default) -> (value, expires_at).
# Only hits (an override present in Redis) are cached, so an empty Redis never
# shadows the settings default. The default is part of the key so a change to
# the env-var default (e.g. via ``override_settings``) naturally misses stale
# entries.
_cache: dict[tuple, tuple[str, float]] = {}
_cache_lock = threading.Lock()


def resolve_model(capability: str, provider: str, *, store=None) -> str:
    """Return the model to use for ``capability`` on ``provider``.

    An enabled Redis override wins; otherwise the settings default is returned.
    ``store`` may be injected for tests.
    """
    default_attr = MODEL_DEFAULTS.get((capability, provider))
    if default_attr is None:
        raise ValueError(f"Pas de modèle par défaut pour {capability}:{provider}")
    default = getattr(settings, default_attr)
    if not getattr(settings, "RUNTIME_CONFIG_ENABLED", True):
        return default

    cache_key = (capability, provider, default)
    now = time.monotonic()
    with _cache_lock:
        hit = _cache.get(cache_key)
        if hit is not None and hit[1] > now:
            return hit[0]
        if hit is not None:
            del _cache[cache_key]

    override = (store or get_runtime_store()).get(f"{capability}:{provider}")
    if not override:
        return default

    ttl = float(getattr(settings, "RUNTIME_CONFIG_CACHE_TTL", 15))
    with _cache_lock:
        _cache[cache_key] = (override, now + ttl)
    return override


def clear_model_cache() -> None:
    """Drop all cached overrides (used in tests and after manual Redis edits)."""
    with _cache_lock:
        _cache.clear()
