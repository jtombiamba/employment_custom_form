"""Provider-agnostic handwriting recognition.

Supports:
- ``mock``: deterministic offline recognition (default in dev/tests).
- ``qwen``: Alibaba Cloud DashScope Qwen-VL (OpenAI-compatible vision).
"""

import base64
import json

from django.conf import settings


class HandwritingRecognitionError(Exception):
    """Raised when handwriting recognition fails."""


def _mock_recognize(image_bytes, recognition_mode, expected_answer):
    return {
        "transcribed_text": expected_answer,
        "confidence": 0.99,
    }


def _qwen_recognize(image_bytes, recognition_mode, expected_answer):
    import urllib3

    http = urllib3.PoolManager()
    image_b64 = base64.b64encode(image_bytes).decode()
    prompt = (
        "Tu es un outil de reconnaissance d'écriture manuscrite pour enfants. "
        "Transcris exactement ce qui est écrit sur l'image, sans rien ajouter. "
        f"Mode de reconnaissance : {recognition_mode}."
    )
    body = json.dumps(
        {
            "model": settings.QWEN_VL_MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:image/png;base64,{image_b64}"},
                        },
                    ],
                }
            ],
        }
    )
    response = http.request(
        "POST",
        f"{settings.QWEN_BASE_URL}/chat/completions",
        body=body,
        headers={
            "Authorization": f"Bearer {settings.QWEN_API_KEY}",
            "Content-Type": "application/json",
        },
        timeout=60.0,
    )
    if response.status != 200:
        raise HandwritingRecognitionError(
            f"Qwen API error {response.status}: {response.data.decode()[:200]}"
        )
    data = json.loads(response.data.decode())
    transcribed = data["choices"][0]["message"]["content"].strip()
    return {
        "transcribed_text": transcribed,
        "confidence": 1.0,
    }


def recognize(image_bytes, *, recognition_mode, expected_answer):
    provider = getattr(settings, "AI_PROVIDER", "mock")
    if provider == "mock" or getattr(settings, "AI_MOCK", True):
        return _mock_recognize(image_bytes, recognition_mode, expected_answer)
    if provider == "qwen":
        return _qwen_recognize(image_bytes, recognition_mode, expected_answer)
    raise HandwritingRecognitionError(f"Fournisseur d'IA inconnu : {provider}")
