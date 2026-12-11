"""Provider-agnostic text-to-speech (narration) facade."""

from .providers import get_provider, provider_name
from .providers.base import TTSSynthesisError

__all__ = ["TTSSynthesisError", "synthesize", "tts_available"]


def tts_available():
    """Return True when a real TTS provider is configured (not mock)."""
    return provider_name("tts") != "mock"


def synthesize(text):
    if not tts_available():
        raise TTSSynthesisError("TTS indisponible (mode mock)")
    return get_provider("tts").synthesize(text)
