"""AI usage accounting: token/character estimates and result shapes.

Pure helpers with no database or Django dependencies so providers can import
them freely. Persistence orchestration lives in :mod:`apps.quests.services.billing`.
"""

import math
from dataclasses import dataclass

from apps.quests.types import ChallengeDict

CHARS_PER_TOKEN = 4

# TTS is billed on the synthesized audio, not just the input text: Gemini TTS
# (and OpenRouter's proxy of it) charges 25 audio tokens per second of speech,
# and French narration runs at roughly 15 characters per second.
TTS_AUDIO_TOKENS_PER_SECOND = 25
TTS_CHARS_PER_SECOND = 15


@dataclass(frozen=True)
class Usage:
    """Token/character counts for a single AI call.

    ``prompt_tokens`` / ``completion_tokens`` come from the provider's
    ``usage`` when available. For per-character billed capabilities (TTS) the
    input is estimated from ``estimated_chars`` and stored in ``prompt_tokens``.
    """

    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_chars: int = 0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass(frozen=True)
class GenerationResult:
    """Challenges produced by the text provider plus their token usage."""

    challenges: list[ChallengeDict]
    usage: Usage
    provider: str


def estimate_tokens(text: str) -> int:
    """Estimate the token count of ``text`` (0 for empty input)."""
    if not text:
        return 0
    return max(1, math.ceil(len(text) / CHARS_PER_TOKEN))


def tts_usage(text: str) -> Usage:
    """Build a TTS usage from source text.

    ``prompt_tokens`` estimates the input text (4 chars/token); ``completion_tokens``
    estimates the generated audio from its spoken duration (25 tokens/second).
    """
    if not text:
        return Usage()
    seconds = max(1, math.ceil(len(text) / TTS_CHARS_PER_SECOND))
    return Usage(
        prompt_tokens=estimate_tokens(text),
        completion_tokens=seconds * TTS_AUDIO_TOKENS_PER_SECOND,
        estimated_chars=len(text),
    )
