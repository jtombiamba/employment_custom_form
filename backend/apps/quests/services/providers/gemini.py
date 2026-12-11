"""Google Gemini providers via the OpenAI SDK compatibility layer."""

import base64
import json

import openai
from django.conf import settings

from ._clients import gemini_client
from .base import HandwritingRecognitionError, QuestGenerationError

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


class GeminiTextProvider:
    def __init__(self, client=None):
        self._client = client or gemini_client()

    def generate_challenges(self, *, grade, subject, topic, count):
        system_prompt = _TEXT_SYSTEM_PROMPT.format(grade=grade, subject=subject)
        user_prompt = f"Crée {count} défis. Thème personnalisé : {topic or 'aucun'}."

        try:
            response = self._client.chat.completions.create(
                model=settings.GEMINI_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
        except openai.OpenAIError as exc:
            raise QuestGenerationError(f"Gemini API error: {exc}") from exc
        content = response.choices[0].message.content
        return json.loads(content)["challenges"]


class GeminiVisionProvider:
    def __init__(self, client=None):
        self._client = client or gemini_client()

    def recognize(self, image_bytes, *, recognition_mode, expected_answer):
        image_b64 = base64.b64encode(image_bytes).decode()
        prompt = _RECOGNITION_PROMPT.format(recognition_mode=recognition_mode)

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
            raise HandwritingRecognitionError(f"Gemini API error: {exc}") from exc
        transcribed = response.choices[0].message.content.strip()
        return {
            "transcribed_text": transcribed,
            "confidence": 1.0,
        }
