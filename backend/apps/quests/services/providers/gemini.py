"""Google Gemini providers (REST via urllib3, x-goog-api-key auth)."""

import base64
import json

from django.conf import settings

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


def _generate_content(http, model, body, error_type):
    response = http.request(
        "POST",
        f"{settings.GEMINI_BASE_URL}/models/{model}:generateContent",
        body=body,
        headers={
            "x-goog-api-key": settings.GEMINI_API_KEY,
            "Content-Type": "application/json",
        },
        timeout=60.0,
    )
    if response.status != 200:
        raise error_type(
            f"Gemini API error {response.status}: {response.data.decode()[:200]}"
        )
    data = json.loads(response.data.decode())
    return data["candidates"][0]["content"]["parts"][0]["text"]


class GeminiTextProvider:
    def generate_challenges(self, *, grade, subject, topic, count):
        import urllib3

        http = urllib3.PoolManager()
        system_prompt = _TEXT_SYSTEM_PROMPT.format(grade=grade, subject=subject)
        user_prompt = f"Crée {count} défis. Thème personnalisé : {topic or 'aucun'}."

        body = json.dumps(
            {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {"responseMimeType": "application/json"},
            }
        )
        content = _generate_content(
            http, settings.GEMINI_MODEL, body, QuestGenerationError
        )
        return json.loads(content)["challenges"]


class GeminiVisionProvider:
    def recognize(self, image_bytes, *, recognition_mode, expected_answer):
        import urllib3

        http = urllib3.PoolManager()
        image_b64 = base64.b64encode(image_bytes).decode()
        prompt = _RECOGNITION_PROMPT.format(recognition_mode=recognition_mode)

        body = json.dumps(
            {
                "contents": [
                    {
                        "role": "user",
                        "parts": [
                            {
                                "inlineData": {
                                    "mimeType": "image/png",
                                    "data": image_b64,
                                }
                            },
                            {"text": prompt},
                        ],
                    }
                ],
            }
        )
        transcribed = _generate_content(
            http, settings.GEMINI_VL_MODEL, body, HandwritingRecognitionError
        ).strip()
        return {
            "transcribed_text": transcribed,
            "confidence": 1.0,
        }
