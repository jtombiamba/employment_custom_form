"""Tests for AI usage accounting (token/character estimates)."""

from apps.quests.services.usage import (
    TTS_AUDIO_TOKENS_PER_SECOND,
    tts_usage,
)


def test_tts_usage_empty_text_is_zero():
    usage = tts_usage("")
    assert usage.prompt_tokens == 0
    assert usage.completion_tokens == 0
    assert usage.estimated_chars == 0
    assert usage.total_tokens == 0


def test_tts_usage_bills_input_text_and_one_second_of_audio():
    usage = tts_usage("Huit plus cinq")  # 14 chars -> 1s of audio
    assert usage.prompt_tokens == 4
    assert usage.completion_tokens == TTS_AUDIO_TOKENS_PER_SECOND
    assert usage.estimated_chars == 14
    assert usage.total_tokens == 4 + TTS_AUDIO_TOKENS_PER_SECOND


def test_tts_usage_scales_audio_tokens_with_duration():
    usage = tts_usage("Compte sur tes doigts")  # 20 chars -> 2s of audio
    assert usage.completion_tokens == 2 * TTS_AUDIO_TOKENS_PER_SECOND


def test_tts_usage_rounds_short_text_up_to_one_second():
    usage = tts_usage("a")  # 1 char -> still a full second of audio
    assert usage.completion_tokens == TTS_AUDIO_TOKENS_PER_SECOND
