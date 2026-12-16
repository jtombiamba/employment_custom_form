"""Provider interfaces and shared exceptions for AI capabilities."""

from typing import Protocol


class AIProviderError(Exception):
    """Base class for AI provider failures, carrying the upstream HTTP status."""

    def __init__(self, message, *, status_code=None):
        super().__init__(message)
        self.status_code = status_code


class QuestGenerationError(AIProviderError):
    """Raised when quest generation fails."""


class HandwritingRecognitionError(AIProviderError):
    """Raised when handwriting recognition fails."""


class VisionUnavailable(HandwritingRecognitionError):
    """Raised when vision AI is unavailable (e.g. circuit open) — answer can be skipped."""


class TTSSynthesisError(AIProviderError):
    """Raised when TTS synthesis fails or is unavailable."""


class TTSUnavailable(TTSSynthesisError):
    """Raised when TTS is not configured (mock) and should be skipped, not retried."""


class CircuitOpenError(AIProviderError):
    """Raised when the circuit breaker is open and the provider call is skipped."""


class TextProvider(Protocol):
    """Generates quest challenges from a natural-language request."""

    def generate_challenges(self, *, grade, subject, topic, count):
        """Return a list of challenge dicts."""


class VisionProvider(Protocol):
    """Recognizes handwritten text from an image."""

    def recognize(self, image_bytes, *, recognition_mode, expected_answer):
        """Return ``{"transcribed_text": str, "confidence": float}``."""


class TTSProvider(Protocol):
    """Synthesizes speech from text."""

    def synthesize(self, text):
        """Return raw audio bytes."""
