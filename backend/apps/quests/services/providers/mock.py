"""Deterministic offline providers (default in dev/tests)."""

import hashlib
import logging
from typing import Any

from apps.quests.services.providers.base import TTSSynthesisError
from apps.quests.services.usage import GenerationResult, Usage
from apps.quests.types import ChallengeDict, RecognitionResult

logger = logging.getLogger(__name__)

# Dimensionality of the deterministic mock embedding vectors.
_MOCK_EMBED_DIM = 32


def _deterministic_vector(text: str) -> list[float]:
    """Map ``text`` to a stable pseudo-random vector in ``[-1, 1]``."""
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return [(digest[i % len(digest)] / 127.5) - 1.0 for i in range(_MOCK_EMBED_DIM)]


MATH_TEMPLATES = [
    {
        "display_text": "8 + 5 = ?",
        "spoken_text": "Huit plus cinq, ça fait combien ?",
        "expected_answer": "13",
        "topic": "addition",
        "hint_text": "Compte à partir de 8, cinq de plus !",
    },
    {
        "display_text": "14 - 6 = ?",
        "spoken_text": "Quatorze moins six, ça fait combien ?",
        "expected_answer": "8",
        "topic": "soustraction",
        "hint_text": "Pars de 14 et recule de 6.",
    },
    {
        "display_text": "7 + 7 = ?",
        "spoken_text": "Sept plus sept, ça fait combien ?",
        "expected_answer": "14",
        "topic": "addition",
        "hint_text": "Deux fois sept, c'est pareil !",
    },
    {
        "display_text": "20 - 9 = ?",
        "spoken_text": "Vingt moins neuf, ça fait combien ?",
        "expected_answer": "11",
        "topic": "soustraction",
        "hint_text": "Recule de 9 à partir de 20.",
    },
]

READING_TEMPLATES = [
    {
        "display_text": "Léo a pris son parapluie et ses bottes avant de sortir. Quel temps fait-il ?",
        "spoken_text": "Léo a pris son parapluie et ses bottes avant de sortir. Quel temps fait-il ?",
        "expected_answer": "opt_b",
        "topic": "compréhension",
        "hint_text": "Pense à quand on porte des bottes et un parapluie.",
        "options": [
            {"label": "Il fait beau", "value": "opt_a", "icon": "☀️"},
            {"label": "Il pleut", "value": "opt_b", "icon": "🌧️"},
            {"label": "Il neige", "value": "opt_c", "icon": "❄️"},
        ],
    },
    {
        "display_text": "Mia a mangé une glace pour se rafraîchir. Quelle saison est-ce ?",
        "spoken_text": "Mia a mangé une glace pour se rafraîchir. Quelle saison est-ce ?",
        "expected_answer": "opt_c",
        "topic": "compréhension",
        "hint_text": "Quand fait-on des glaces pour se rafraîchir ?",
        "options": [
            {"label": "L'hiver", "value": "opt_a", "icon": "⛄"},
            {"label": "L'automne", "value": "opt_b", "icon": "🍂"},
            {"label": "L'été", "value": "opt_c", "icon": "🌞"},
        ],
    },
]


def _normalize_alias(answer: Any) -> list[str]:
    """Return a numeric alias list for numeric answers, else empty."""
    return [answer] if str(answer).isdigit() else []


def _challenge_from_template(
    template: dict[str, Any], subject: str, order_index: int
) -> ChallengeDict:
    if subject == "reading":
        return {
            "order_index": order_index,
            "subject": "reading",
            "topic": template["topic"],
            "input_type": "multiple_choice",
            "display_text": template["display_text"],
            "spoken_text": template["spoken_text"],
            "hint_text": template["hint_text"],
            "expected_answer": template["expected_answer"],
            "accepted_aliases": [],
            "recognition_mode": "option",
            "points": 15,
            "options": [
                {"order_index": i, **opt} for i, opt in enumerate(template["options"])
            ],
        }
    return {
        "order_index": order_index,
        "subject": "math",
        "topic": template["topic"],
        "input_type": "number_pad",
        "display_text": template["display_text"],
        "spoken_text": template["spoken_text"],
        "hint_text": template["hint_text"],
        "expected_answer": template["expected_answer"],
        "accepted_aliases": _normalize_alias(template["expected_answer"]),
        "recognition_mode": "numeric_digit",
        "points": 15,
        "options": [],
    }


class MockTextProvider:
    def generate_challenges(
        self,
        *,
        grade: str,
        subject: str,
        topic: str,
        count: int,
        context: list[str] | None = None,
    ) -> GenerationResult:
        logger.info("AI text call provider=mock (no external call)")
        subjects = {
            "math": ["math"],
            "reading": ["reading"],
            "mixed": ["math", "reading"],
        }.get(subject, ["math"])

        challenges = []
        for i in range(count):
            subject_i = subjects[i % len(subjects)]
            templates = MATH_TEMPLATES if subject_i == "math" else READING_TEMPLATES
            template = templates[i % len(templates)]
            challenge = _challenge_from_template(template, subject_i, i)
            if topic:
                challenge["topic"] = topic
            challenges.append(challenge)
        return GenerationResult(challenges=challenges, usage=Usage(), provider="mock")


class MockEmbeddingProvider:
    def embed(self, texts: list[str]) -> list[list[float]]:
        logger.info("AI embedding call provider=mock (no external call)")
        return [_deterministic_vector(text) for text in texts]


class MockVisionProvider:
    def recognize(
        self, image_bytes: bytes, *, recognition_mode: str, expected_answer: str
    ) -> RecognitionResult:
        logger.info("AI vision call provider=mock (no external call)")
        return {
            "transcribed_text": expected_answer,
            "confidence": 0.99,
        }


class MockTTSProvider:
    def synthesize(self, text: str) -> bytes:
        logger.info("AI tts call provider=mock (no external call)")
        raise TTSSynthesisError("TTS indisponible (mode mock)")
