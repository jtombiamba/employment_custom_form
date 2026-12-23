"""Tests for the OpenRouter TTS provider."""

import json

import httpx
import pytest
from django.test import override_settings

from apps.quests.services.providers.base import TTSSynthesisError
from apps.quests.services.providers.openrouter import (
    OpenRouterTTSProvider,
    build_openrouter_tts_payload,
)


def _client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def _ok(content: bytes) -> httpx.Response:
    return httpx.Response(200, content=content)


def _transient(status_code: int) -> httpx.Response:
    return httpx.Response(status_code)


def test_synthesize_returns_wav_when_container_present():
    wav = b"RIFF" + b"\x00" * 40
    client = _client(lambda request: _ok(wav))
    assert OpenRouterTTSProvider(client=client).synthesize("Bonjour") == wav


def test_synthesize_wraps_headerless_pcm_into_wav():
    client = _client(lambda request: _ok(b"\x00\x01\x02\x03"))
    audio = OpenRouterTTSProvider(client=client).synthesize("Bonjour")
    assert audio.startswith(b"RIFF")


def test_synthesize_posts_expected_payload():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("Authorization")
        captured["body"] = json.loads(request.content)
        return _ok(b"RIFF" + b"\x00" * 40)

    OpenRouterTTSProvider(client=_client(handler)).synthesize("Bonjour")
    assert captured["url"].endswith("/audio/speech")
    assert captured["auth"] == "Bearer "
    assert captured["body"]["model"] == "google/gemini-3.8-flash-lite-tts"
    assert captured["body"]["input"] == "Bonjour"
    assert captured["body"]["response_format"] == "wav"
    assert captured["body"]["voice"] == "Kore"


@override_settings(OPENROUTER_TTS_VOICE="Kore")
def test_synthesize_includes_voice_when_configured():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return _ok(b"RIFF" + b"\x00" * 40)

    OpenRouterTTSProvider(client=_client(handler)).synthesize("Bonjour")
    assert captured["body"]["voice"] == "Kore"


def _payload(**overrides):
    params = {
        "text": "Bonjour",
        "model": "google/gemini-3.8-flash-lite-tts",
        "voice": "Kore",
        "response_format": "wav",
        "instructions": "",
        "provider_options": None,
    }
    params.update(overrides)
    return build_openrouter_tts_payload(**params)


def test_build_payload_includes_instructions_as_style():
    payload = _payload(instructions="speaking slowly, warmly and clearly")
    assert payload["instructions"] == "speaking slowly, warmly and clearly"


def test_build_payload_merges_provider_options():
    options = {"google-ai-studio": {"temperature": 0.7}}
    payload = _payload(provider_options=options)
    assert payload["provider"] == {"options": options}


def test_build_payload_omits_empty_instructions_and_options():
    payload = _payload()
    assert "instructions" not in payload
    assert "provider" not in payload


def test_build_payload_omits_voice_when_empty():
    payload = _payload(voice="")
    assert "voice" not in payload


@override_settings(OPENROUTER_TTS_INSTRUCTIONS="speaking slowly, warmly")
def test_synthesize_includes_instructions_when_configured():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return _ok(b"RIFF" + b"\x00" * 40)

    OpenRouterTTSProvider(client=_client(handler)).synthesize("Bonjour")
    assert captured["body"]["instructions"] == "speaking slowly, warmly"


@override_settings(
    OPENROUTER_TTS_PROVIDER_OPTIONS={"google-ai-studio": {"temperature": 0.7}}
)
def test_synthesize_includes_provider_options_when_configured():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return _ok(b"RIFF" + b"\x00" * 40)

    OpenRouterTTSProvider(client=_client(handler)).synthesize("Bonjour")
    assert captured["body"]["provider"] == {
        "options": {"google-ai-studio": {"temperature": 0.7}}
    }


def test_synthesize_omits_instructions_and_provider_options_by_default():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        return _ok(b"RIFF" + b"\x00" * 40)

    OpenRouterTTSProvider(client=_client(handler)).synthesize("Bonjour")
    assert "instructions" not in captured["body"]
    assert "provider" not in captured["body"]


def test_synthesize_retries_then_succeeds_on_transient_error():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) < 3:
            return _transient(429)
        return _ok(b"RIFF" + b"\x00" * 40)

    audio = OpenRouterTTSProvider(client=_client(handler)).synthesize("Bonjour")
    assert audio.startswith(b"RIFF")
    assert len(calls) == 3


def test_synthesize_raises_when_transient_attempts_exhausted():
    client = _client(lambda request: _transient(429))
    with pytest.raises(TTSSynthesisError) as excinfo:
        OpenRouterTTSProvider(client=client).synthesize("Bonjour")
    assert excinfo.value.status_code == 429


def test_synthesize_raises_without_retry_on_non_transient_4xx():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return _transient(400)

    with pytest.raises(TTSSynthesisError) as excinfo:
        OpenRouterTTSProvider(client=_client(handler)).synthesize("Bonjour")
    assert excinfo.value.status_code == 400
    assert len(calls) == 1
