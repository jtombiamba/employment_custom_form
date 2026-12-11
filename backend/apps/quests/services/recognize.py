"""Provider-agnostic handwriting recognition facade."""

from .providers import get_provider
from .providers.base import HandwritingRecognitionError

__all__ = ["HandwritingRecognitionError", "recognize"]


def recognize(image_bytes, *, recognition_mode, expected_answer):
    return get_provider("vision").recognize(
        image_bytes, recognition_mode=recognition_mode, expected_answer=expected_answer
    )
