"""Alibaba Cloud DashScope (OpenAI-compatible) providers via the OpenAI SDK."""

import base64
import json

import openai
from django.conf import settings

from ._clients import qwen_client
from .base import HandwritingRecognitionError, QuestGenerationError, TTSSynthesisError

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


class QwenTextProvider:
    def __init__(self, client=None):
        self._client = client or qwen_client()

    def generate_challenges(self, *, grade, subject, topic, count):
        system_prompt = _TEXT_SYSTEM_PROMPT.format(grade=grade, subject=subject)
        user_prompt = f"Crée {count} défis. Thème personnalisé : {topic or 'aucun'}."

        try:
            response = self._client.chat.completions.create(
                model=settings.QWEN_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
            )
        except openai.OpenAIError as exc:
            raise QuestGenerationError(f"Qwen API error: {exc}") from exc
        content = response.choices[0].message.content
        return json.loads(content)["challenges"]


class QwenVisionProvider:
    def __init__(self, client=None):
        self._client = client or qwen_client()

    def recognize(self, image_bytes, *, recognition_mode, expected_answer):
        image_b64 = base64.b64encode(image_bytes).decode()
        prompt = _RECOGNITION_PROMPT.format(recognition_mode=recognition_mode)

        try:
            response = self._client.chat.completions.create(
                model=settings.QWEN_VL_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{image_b64}"
                                },
                            },
                        ],
                    }
                ],
            )
        except openai.OpenAIError as exc:
            raise HandwritingRecognitionError(f"Qwen API error: {exc}") from exc
        transcribed = response.choices[0].message.content.strip()
        return {
            "transcribed_text": transcribed,
            "confidence": 1.0,
        }


class QwenTTSProvider:
    def __init__(self, client=None):
        self._client = client or qwen_client()

    def synthesize(self, text):
        try:
            response = self._client.post(
                "/audio/speech",
                body={
                    "model": settings.QWEN_TTS_MODEL,
                    "input": {"text": text},
                    "parameters": {"language": "fr-FR", "speaking_rate": 0.92},
                },
            )
        except openai.OpenAIError as exc:
            raise TTSSynthesisError(f"Qwen TTS error: {exc}") from exc
        return response.content
