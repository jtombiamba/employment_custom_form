"""Google Gemini providers via the OpenAI SDK compatibility layer."""

import base64
import json
import logging
import time

import openai
from django.conf import settings

from apps.quests.services.providers._clients import gemini_client
from apps.quests.services.providers.base import (
    HandwritingRecognitionError,
    QuestGenerationError,
)

logger = logging.getLogger(__name__)

_TEXT_SYSTEM_PROMPT = (
    "Tu es un assistant pédagogique qui crée des défis pour des enfants "
    "de niveau {grade}. Matière : {subject}. "
    "Réponds UNIQUEMENT avec un objet JSON valide contenant une clé "
    '"challenges" : une liste de défis. Chaque défi a : subject (math|reading), '
    "topic, input_type (number_pad|multiple_choice), display_text, spoken_text, "
    "hint_text, expected_answer, accepted_aliases (liste), recognition_mode "
    "(numeric_digit|option), points, options (liste d'objets avec order_index, "
    "label, value, icon). Écris tout en français."
)

_RECOGNITION_PROMPT = (
    "Tu es un outil de reconnaissance d'écriture manuscrite pour enfants. "
    "Transcris exactement ce qui est écrit sur l'image, sans rien ajouter. "
    "Mode de reconnaissance : {recognition_mode}."
)


def _log_api_error(provider, capability, exc):
    """Log HTTP-level details of an OpenAI SDK error at ERROR level."""
    logger.error(
        "AI API HTTP error provider=%s capability=%s type=%s status_code=%s request_id=%s message=%s",
        provider,
        capability,
        type(exc).__name__,
        getattr(exc, "status_code", None),
        getattr(exc, "request_id", None),
        exc,
    )


def _parse_challenges(content):
    """Extract the ``challenges`` list from a Gemini JSON response.

    Gemini sometimes wraps the JSON in Markdown code fences, so we locate the
    outermost JSON object before decoding.
    """
    start = content.find("{")
    end = content.rfind("}")
    if start == -1 or end <= start:
        raise QuestGenerationError("Réponse Gemini invalide (aucun JSON retourné)")
    try:
        data = json.loads(content[start : end + 1])
    except json.JSONDecodeError as exc:
        raise QuestGenerationError(f"Réponse Gemini invalide: {exc}") from exc
    if not isinstance(data, dict) or "challenges" not in data:
        raise QuestGenerationError(
            "Réponse Gemini invalide (clé « challenges » manquante)"
        )
    return data["challenges"]


class GeminiTextProvider:
    def __init__(self, client=None):
        self._client = client or gemini_client()

    def generate_challenges(self, *, grade, subject, topic, count):
        system_prompt = _TEXT_SYSTEM_PROMPT.format(grade=grade, subject=subject)
        user_prompt = f"Crée {count} défis. Thème personnalisé : {topic or 'aucun'}."
        start = time.monotonic()

        try:
            response = self._client.chat.completions.create(
                model=settings.GEMINI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
        except openai.OpenAIError as exc:
            _log_api_error("gemini", "text", exc)
            raise QuestGenerationError(
                f"Gemini API error: {exc}",
                status_code=getattr(exc, "status_code", None),
            ) from exc
        duration_ms = (time.monotonic() - start) * 1000
        usage = getattr(response, "usage", None)
        logger.info(
            "AI text call model=%s provider=gemini duration_ms=%.0f prompt_tokens=%s completion_tokens=%s",
            settings.GEMINI_MODEL,
            duration_ms,
            getattr(usage, "prompt_tokens", None),
            getattr(usage, "completion_tokens", None),
        )
        content = response.choices[0].message.content
        return _parse_challenges(content)


class GeminiVisionProvider:
    def __init__(self, client=None):
        self._client = client or gemini_client()

    def recognize(self, image_bytes, *, recognition_mode, expected_answer):
        image_b64 = base64.b64encode(image_bytes).decode()
        prompt = _RECOGNITION_PROMPT.format(recognition_mode=recognition_mode)
        start = time.monotonic()

        try:
            response = self._client.chat.completions.create(
                model=settings.GEMINI_VL_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{image_b64}"
                                },
                            },
                            {"type": "text", "text": prompt},
                        ],
                    }
                ],
            )
        except openai.OpenAIError as exc:
            _log_api_error("gemini", "vision", exc)
            raise HandwritingRecognitionError(
                f"Gemini API error: {exc}",
                status_code=getattr(exc, "status_code", None),
            ) from exc
        duration_ms = (time.monotonic() - start) * 1000
        usage = getattr(response, "usage", None)
        logger.info(
            "AI vision call model=%s provider=gemini duration_ms=%.0f prompt_tokens=%s completion_tokens=%s",
            settings.GEMINI_VL_MODEL,
            duration_ms,
            getattr(usage, "prompt_tokens", None),
            getattr(usage, "completion_tokens", None),
        )
        transcribed = response.choices[0].message.content.strip()
        return {
            "transcribed_text": transcribed,
            "confidence": 1.0,
        }
