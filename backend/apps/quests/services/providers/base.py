"""Provider interfaces and shared exceptions for AI capabilities."""

from typing import Protocol


class QuestGenerationError(Exception):
    """Raised when quest generation fails."""


class HandwritingRecognitionError(Exception):
    """Raised when handwriting recognition fails."""


class TTSSynthesisError(Exception):
    """Raised when TTS synthesis fails or is unavailable."""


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
