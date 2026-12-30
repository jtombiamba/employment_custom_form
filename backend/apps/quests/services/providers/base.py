"""Provider interfaces and shared exceptions for AI capabilities."""

from typing import Protocol

from apps.quests.services.usage import GenerationResult
from apps.quests.types import RecognitionResult

TEXT_SYSTEM_PROMPT = (
    "Tu es un assistant pédagogique qui crée des défis pour des enfants "
    "de niveau {grade}. Matière : {subject} (math | reading | mixed). "
    "Réponds UNIQUEMENT avec un objet JSON valide contenant une clé "
    '"challenges" : une liste de défis. '
    "Règles de répartition : "
    '- matière "math" : uniquement input_type "number_pad", recognition_mode '
    '"numeric_digit", options []. '
    '- matière "reading" : défis de compréhension input_type "multiple_choice", '
    'recognition_mode "option", avec 3 options. '
    '- matière "mixed" : alterne math (number_pad) et lecture (multiple_choice). '
    "- Dictée : uniquement si le thème demandé par l'utilisateur évoque la "
    "dictée, l'orthographe, des mots à écrire ou à mémoriser. Dans ce cas, "
    'produis des défis input_type "dictee", recognition_mode "word_text" : '
    "l'enfant entend un mot ou une courte phrase et l'écrit sur l'ardoise. "
    "display_text et spoken_text doivent être IDENTIQUES (le texte dicté n'est "
    "pas affiché à l'écran), expected_answer doit être égal à ce même texte, "
    "options [], accepted_aliases liste les fautes courantes (accents, "
    "singulier/pluriel), show_letter_boxes true pour afficher une case par "
    "lettre. "
    "Chaque défi contient : subject (math|reading), topic, input_type "
    "(number_pad|multiple_choice|dictee|handwriting_pad), display_text, "
    "spoken_text, hint_text, expected_answer, accepted_aliases (liste), "
    "recognition_mode (numeric_digit|option|word_text), points, "
    "show_letter_boxes (booléen), options (liste d'objets avec order_index, "
    "label, value, icon). "
    "Contraintes : spoken_text, hint_text et display_text limités à 255 "
    "caractères. Pour une dictée, display_text == spoken_text == "
    "expected_answer. Écris tout en français."
)


def build_text_user_prompt(
    count: int, topic: str, context: list[str] | None = None
) -> str:
    """Build the user prompt, appending retrieved curriculum context when present."""
    prompt = f"Crée {count} défis. Thème personnalisé : {topic or 'aucun'}."
    if context:
        excerpts = "\n".join(f"- {excerpt}" for excerpt in context)
        prompt += (
            "\n\nContexte (programmes officiels) : appuie-toi sur ces extraits "
            "pour que les défis correspondent au niveau et aux attendus du "
            f"programme.\n{excerpts}"
        )
    return prompt


class AIProviderError(Exception):
    """Base class for AI provider failures, carrying the upstream HTTP status."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class QuestGenerationError(AIProviderError):
    """Raised when quest generation fails."""


class EmbeddingError(AIProviderError):
    """Raised when embedding generation fails."""


class HandwritingRecognitionError(AIProviderError):
    """Raised when handwriting recognition fails."""


class VisionUnavailable(HandwritingRecognitionError):
    """Raised when vision AI is unavailable (e.g. circuit open) — answer can be skipped."""


class TTSSynthesisError(AIProviderError):
    """Raised when TTS synthesis fails or is unavailable."""


class TTSUnavailable(TTSSynthesisError):
    """Raised when TTS is not configured (mock) and should be skipped, not retried."""


class TTSRateLimited(TTSSynthesisError):
    """Raised when the rate limiter defers synthesis to a later window.

    ``retry_after`` (seconds) is honored by the durable job system so the job is
    rescheduled to the next quota window instead of retrying immediately.
    """

    def __init__(self, message: str, *, retry_after: float) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class CircuitOpenError(AIProviderError):
    """Raised when the circuit breaker is open and the provider call is skipped."""


class TextProvider(Protocol):
    """Generates quest challenges from a natural-language request."""

    def generate_challenges(
        self,
        *,
        grade: str,
        subject: str,
        topic: str,
        count: int,
        context: list[str] | None = None,
    ) -> GenerationResult:
        """Return challenges plus the token usage of the call."""


class EmbeddingProvider(Protocol):
    """Embeds texts into dense vectors for retrieval."""

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Return one dense vector per input text."""


class VisionProvider(Protocol):
    """Recognizes handwritten text from an image."""

    def recognize(
        self, image_bytes: bytes, *, recognition_mode: str, expected_answer: str
    ) -> RecognitionResult:
        """Return ``{"transcribed_text": str, "confidence": float}``."""


class TTSProvider(Protocol):
    """Synthesizes speech from text."""

    def synthesize(self, text: str) -> bytes:
        """Return raw audio bytes."""
