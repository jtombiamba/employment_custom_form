"""Provider-agnostic text-to-speech (narration).

Supports:
- ``mock``: no real TTS provider configured. The frontend falls back to browser
  ``speechSynthesis`` so questions are still read aloud in dev/tests.
- ``qwen``: Alibaba Cloud DashScope CosyVoice (French supported).
"""

import json

from django.conf import settings


class TTSSynthesisError(Exception):
    """Raised when TTS synthesis fails or is unavailable."""


def _qwen_synthesize(text):
    import urllib3

    http = urllib3.PoolManager()
    body = json.dumps(
        {
            "model": settings.QWEN_TTS_MODEL,
            "input": {"text": text},
            "parameters": {"language": "fr-FR", "speaking_rate": 0.92},
        }
    )
    response = http.request(
        "POST",
        f"{settings.QWEN_BASE_URL}/audio/speech",
        body=body,
        headers={
            "Authorization": f"Bearer {settings.QWEN_API_KEY}",
            "Content-Type": "application/json",
        },
        timeout=60.0,
    )
    if response.status != 200:
        raise TTSSynthesisError(
            f"Qwen TTS error {response.status}: {response.data.decode()[:200]}"
        )
    return response.data


def tts_available():
    """Return True when a real TTS provider is configured (not mock)."""
    provider = getattr(settings, "AI_PROVIDER", "mock")
    return provider != "mock" and not getattr(settings, "AI_MOCK", True)


def synthesize(text):
    if not tts_available():
        raise TTSSynthesisError("TTS indisponible (mode mock)")
    provider = getattr(settings, "AI_PROVIDER", "mock")
    if provider == "qwen":
        return _qwen_synthesize(text)
    raise TTSSynthesisError(f"Fournisseur d'IA inconnu : {provider}")
