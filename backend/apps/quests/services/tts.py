"""Provider-agnostic text-to-speech (narration).

Supports:
- ``mock``: deterministic offline synthesis (default in dev/tests).
- ``qwen``: Alibaba Cloud DashScope CosyVoice (French supported).
"""

import json

from django.conf import settings


class TTSSynthesisError(Exception):
    """Raised when TTS synthesis fails."""


def _mock_synthesize(text):
    # Deterministic pseudo-MP3 payload so storage round-trips can be tested.
    return b"\x00\x00\x00\x00" + text.encode("utf-8")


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


def synthesize(text):
    provider = getattr(settings, "AI_PROVIDER", "mock")
    if provider == "mock" or getattr(settings, "AI_MOCK", True):
        return _mock_synthesize(text)
    if provider == "qwen":
        return _qwen_synthesize(text)
    raise TTSSynthesisError(f"Fournisseur d'IA inconnu : {provider}")
