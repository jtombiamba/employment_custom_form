import base64
import io
import json
import wave

import httpx
import openai
import pytest
from django.test import override_settings

from apps.quests.services.providers import get_provider, provider_name
from apps.quests.services.providers._clients import (
    gemini_vision_client,
    qwen_vision_client,
)
from apps.quests.services.providers.base import (
    QuestGenerationError,
    TTSSynthesisError,
    build_text_user_prompt,
)
from apps.quests.services.providers.gemini import (
    GeminiTextProvider,
    GeminiTTSProvider,
    GeminiVisionProvider,
    _parse_challenges,
)
from apps.quests.services.providers.mock import MockTextProvider
from apps.quests.services.providers.qwen import (
    QwenTextProvider,
    QwenTTSProvider,
    QwenVisionProvider,
)


@override_settings(
    AI_MOCK=False,
    AI_TEXT_PROVIDER="gemini",
    AI_VISION_PROVIDER="gemini",
    AI_TTS_PROVIDER="qwen",
)
def test_registry_routes_per_capability():
    assert isinstance(get_provider("text"), GeminiTextProvider)
    assert isinstance(get_provider("vision"), GeminiVisionProvider)
    assert isinstance(get_provider("tts"), QwenTTSProvider)


@override_settings(AI_MOCK=True, AI_TEXT_PROVIDER="gemini")
def test_ai_mock_forces_mock():
    assert provider_name("text") == "mock"
    assert isinstance(get_provider("text"), MockTextProvider)


@override_settings(AI_MOCK=False, AI_PROVIDER="qwen", AI_TEXT_PROVIDER="")
def test_per_capability_falls_back_to_legacy_provider():
    assert provider_name("text") == "qwen"


@override_settings(AI_MOCK=False, AI_PROVIDER="gemini", AI_TTS_PROVIDER="qwen")
def test_tts_stays_qwen_when_text_uses_gemini():
    assert provider_name("text") == "gemini"
    assert provider_name("tts") == "qwen"


@override_settings(AI_MOCK=False, AI_TTS_PROVIDER="gemini")
def test_registry_routes_gemini_tts():
    assert isinstance(get_provider("tts"), GeminiTTSProvider)


class FakeMessage:
    def __init__(self, content):
        self.content = content


class FakeChatResponse:
    def __init__(self, content):
        self.choices = [type("Choice", (), {"message": FakeMessage(content)})()]


class FakePostResponse:
    def __init__(self, json_body=None, content=b""):
        self._json = json_body
        self.content = content

    def json(self):
        return self._json


class FakeCompletions:
    def __init__(self, client):
        self._client = client

    def create(self, **kwargs):
        self._client.chat_kwargs = kwargs
        return self._client.chat_response


class FakeChat:
    def __init__(self, client):
        self.completions = FakeCompletions(client)


class FakeOpenAI:
    def __init__(self, chat_content=None, post_json=None):
        self.chat_response = FakeChatResponse(chat_content)
        self.chat = FakeChat(self)
        self.chat_kwargs = None
        self.post_calls = []
        self._post_json = post_json

    def post(self, path, body=None, cast_to=None):
        self.post_calls.append({"path": path, "body": body, "cast_to": cast_to})
        return FakePostResponse(json_body=self._post_json)


@override_settings(
    AI_MOCK=False,
    GEMINI_MODEL="gemini-2.5-flash-lite",
    GEMINI_VL_MODEL="gemini-2.5-flash-lite",
)
def test_gemini_text_request_shape():
    client = FakeOpenAI(chat_content=json.dumps({"challenges": [{"subject": "math"}]}))
    result = GeminiTextProvider(client=client).generate_challenges(
        grade="CP", subject="math", topic="", count=1
    )
    assert result.challenges == [{"subject": "math"}]

    kwargs = client.chat_kwargs
    assert kwargs["model"] == "gemini-2.5-flash-lite"
    assert kwargs["response_format"] == {"type": "json_object"}
    messages = kwargs["messages"]
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"


def test_gemini_parser_strips_code_fences():
    content = '```json\n{"challenges": [{"subject": "math"}]}\n```'
    assert _parse_challenges(content) == [{"subject": "math"}]


def test_gemini_parser_repairs_trailing_comma():
    content = '{"challenges": [{"subject": "math",},],}'
    assert _parse_challenges(content) == [{"subject": "math"}]


def test_gemini_parser_rejects_missing_challenges_key():
    with pytest.raises(QuestGenerationError):
        _parse_challenges('{"not_challenges": []}')


def test_gemini_parser_rejects_no_json():
    with pytest.raises(QuestGenerationError):
        _parse_challenges("pas de json ici")


def test_build_text_user_prompt_without_context():
    prompt = build_text_user_prompt(3, "les fractions")
    assert "3 défis" in prompt
    assert "les fractions" in prompt
    assert "programmes officiels" not in prompt


def test_build_text_user_prompt_injects_context():
    prompt = build_text_user_prompt(2, "", ["passage un", "passage deux"])
    assert "programmes officiels" in prompt
    assert "passage un" in prompt
    assert "passage deux" in prompt


@override_settings(AI_MOCK=False, GEMINI_MODEL="gemini-2.5-flash-lite")
def test_gemini_text_injects_context():
    client = FakeOpenAI(chat_content=json.dumps({"challenges": [{"subject": "math"}]}))
    GeminiTextProvider(client=client).generate_challenges(
        grade="CP", subject="math", topic="", count=1, context=["extrait officiel"]
    )
    user = client.chat_kwargs["messages"][1]["content"]
    assert "extrait officiel" in user
    assert "programmes officiels" in user


@override_settings(AI_MOCK=False, GEMINI_VL_MODEL="gemini-2.5-flash-lite")
def test_gemini_vision_request_shape():
    client = FakeOpenAI(chat_content="chat\n")
    result = GeminiVisionProvider(client=client).recognize(
        b"\x89PNG", recognition_mode="word_text", expected_answer="chat"
    )
    assert result == {"transcribed_text": "chat", "confidence": 1.0}

    kwargs = client.chat_kwargs
    assert kwargs["model"] == "gemini-2.5-flash-lite"
    content = kwargs["messages"][0]["content"]
    assert content[0]["type"] == "image_url"
    assert content[0]["image_url"]["url"].startswith("data:image/png;base64,")


@override_settings(AI_MOCK=False, QWEN_MODEL="qwen-plus")
def test_qwen_text_request_shape():
    client = FakeOpenAI(chat_content=json.dumps({"challenges": [{"subject": "math"}]}))
    result = QwenTextProvider(client=client).generate_challenges(
        grade="CP", subject="math", topic="", count=1
    )
    assert result.challenges == [{"subject": "math"}]

    kwargs = client.chat_kwargs
    assert kwargs["model"] == "qwen-plus"
    assert kwargs["response_format"] == {"type": "json_object"}


@override_settings(AI_MOCK=False, QWEN_VL_MODEL="qwen-vl-max")
def test_qwen_vision_request_shape():
    client = FakeOpenAI(chat_content="chat\n")
    result = QwenVisionProvider(client=client).recognize(
        b"\x89PNG", recognition_mode="word_text", expected_answer="chat"
    )
    assert result == {"transcribed_text": "chat", "confidence": 1.0}
    assert client.chat_kwargs["model"] == "qwen-vl-max"


@override_settings(
    AI_MOCK=False,
    QWEN_TTS_MODEL="qwen3-tts-flash",
    QWEN_TTS_VOICE="Cherry",
    QWEN_TTS_LANGUAGE="French",
    QWEN_TTS_RATE=0.85,
)
def test_qwen_tts_request_shape():
    client = FakeOpenAI(
        post_json={"output": {"audio": {"url": "http://fake/audio.wav"}}}
    )
    downloaded = []

    def downloader(url):
        downloaded.append(url)
        return b"fake-wav"

    result = QwenTTSProvider(client=client, downloader=downloader).synthesize("Bonjour")
    assert result == b"fake-wav"

    call = client.post_calls[0]
    assert call["path"] == "/services/aigc/multimodal-generation/generation"
    assert call["body"]["model"] == "qwen3-tts-flash"
    assert call["body"]["input"] == {
        "text": "Bonjour",
        "voice": "Cherry",
        "language_type": "French",
    }
    assert call["body"]["parameters"] == {"rate": 0.85}
    assert call["cast_to"] is not None
    assert downloaded == ["http://fake/audio.wav"]


@override_settings(AI_MOCK=False)
def test_qwen_tts_wraps_unexpected_error():
    class RaisingClient:
        def post(self, *args, **kwargs):
            raise TypeError(
                "SyncAPIClient.post() missing 1 required keyword-only argument: 'cast_to'"
            )

    provider = QwenTTSProvider(client=RaisingClient())
    with pytest.raises(TTSSynthesisError):
        provider.synthesize("Bonjour")


@override_settings(AI_MOCK=False)
def test_qwen_tts_retries_transient_invalid_voice(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda seconds: None)

    class FlakyClient:
        def __init__(self):
            self.calls = 0

        def post(self, *args, **kwargs):
            self.calls += 1
            if self.calls < 3:
                error = openai.OpenAIError(
                    "Error code: 400 - Invalid voice specified, the requested "
                    "voice does not exist or is not licensed for use"
                )
                error.status_code = 400
                raise error
            return FakePostResponse(
                json_body={"output": {"audio": {"url": "http://fake/audio.wav"}}}
            )

    client = FlakyClient()
    provider = QwenTTSProvider(client=client, downloader=lambda url: b"ok")

    result = provider.synthesize("Bonjour")

    assert result == b"ok"
    assert client.calls == 3


@override_settings(AI_MOCK=False)
def test_qwen_tts_wraps_http_error():
    class ErrorClient:
        def post(self, *args, **kwargs):
            error = openai.OpenAIError("Error code: 404")
            error.status_code = 404
            raise error

    provider = QwenTTSProvider(client=ErrorClient())
    with pytest.raises(TTSSynthesisError) as exc_info:
        provider.synthesize("Bonjour")
    assert exc_info.value.status_code == 404


@override_settings(AI_MOCK=False)
def test_qwen_tts_wraps_download_error():
    client = FakeOpenAI(
        post_json={"output": {"audio": {"url": "http://fake/audio.wav"}}}
    )

    def downloader(url):
        raise RuntimeError("download failed")

    provider = QwenTTSProvider(client=client, downloader=downloader)
    with pytest.raises(TTSSynthesisError):
        provider.synthesize("Bonjour")


def test_vision_clients_use_bounded_timeout():
    """Vision clients must fail fast instead of using the 600s SDK default."""
    for client in (qwen_vision_client(), gemini_vision_client()):
        timeout = client.timeout
        assert timeout.connect == 5.0
        assert timeout.read == 15.0


class FakeHttpxResponse:
    def __init__(self, json_body=None, status_code=200, headers=None):
        self._json = json_body
        self.status_code = status_code
        self.headers = httpx.Headers(headers or {})

    def raise_for_status(self):
        if self.status_code >= 400:
            request = httpx.Request("POST", "https://example.com")
            raise httpx.HTTPStatusError(
                f"HTTP {self.status_code}", request=request, response=self
            )

    def json(self):
        return self._json


class FakeGeminiTTSClient:
    def __init__(self, json_body=None, status_code=200):
        self._json = json_body
        self.status_code = status_code
        self.post_calls = []

    def post(self, url, headers=None, json=None):
        self.post_calls.append({"url": url, "headers": headers, "json": json})
        return FakeHttpxResponse(json_body=self._json, status_code=self.status_code)


@override_settings(
    AI_MOCK=False,
    GEMINI_API_KEY="test-key",
    GEMINI_TTS_MODEL="gemini-3.8-flash-lite-tts",
    GEMINI_TTS_VOICE="fr-fr-tutor-2",
    GEMINI_TTS_STYLE="speaking slowly, warmly and clearly",
)
def test_gemini_tts_request_shape():
    wav = b"RIFF" + b"\x00" * 16
    body = {
        "steps": [
            {
                "type": "model_output",
                "content": [
                    {
                        "type": "audio",
                        "data": base64.b64encode(wav).decode(),
                        "sample_rate": 24000,
                        "channels": 1,
                    }
                ],
            }
        ]
    }
    client = FakeGeminiTTSClient(json_body=body)
    result = GeminiTTSProvider(client=client).synthesize("Bonjour")
    assert result == wav

    call = client.post_calls[0]
    assert (
        call["url"] == "https://generativelanguage.googleapis.com/v1beta/interactions"
    )
    assert call["headers"]["x-goog-api-key"] == "test-key"
    assert call["json"]["model"] == "gemini-3.8-flash-lite-tts"
    assert call["json"]["response_format"] == {"type": "audio"}
    assert call["json"]["generation_config"]["speech_config"] == [
        {"voice": "fr-fr-tutor-2"}
    ]
    content = call["json"]["input"][0]["content"][0]
    assert content["text"] == "Bonjour"
    assert content["annotations"] == [
        {"type": "speech_metadata", "style": "speaking slowly, warmly and clearly"}
    ]


@override_settings(
    AI_MOCK=False,
    GEMINI_TTS_MODEL="gemini-3.8-flash-lite-tts",
    GEMINI_TTS_VOICE="fr-fr-tutor-2",
    GEMINI_TTS_STYLE="",
)
def test_gemini_tts_omits_style_when_unset():
    from apps.quests.services.providers.gemini import _build_gemini_tts_payload

    payload = _build_gemini_tts_payload("Bonjour", "gemini-3.8-flash-lite-tts")
    content = payload["input"][0]["content"][0]
    assert content["text"] == "Bonjour"
    assert "annotations" not in content


def test_gemini_tts_wraps_pcm_when_not_wav():
    pcm = b"\x00\x00\x01\x00"
    body = {
        "steps": [
            {
                "type": "model_output",
                "content": [
                    {
                        "type": "audio",
                        "data": base64.b64encode(pcm).decode(),
                        "sample_rate": 24000,
                        "channels": 1,
                    }
                ],
            }
        ]
    }
    client = FakeGeminiTTSClient(json_body=body)
    result = GeminiTTSProvider(client=client).synthesize("Bonjour")
    assert result.startswith(b"RIFF")


def test_gemini_pcm_to_wav_wraps_header():
    from apps.quests.services.transcoding import pcm_to_wav

    pcm = b"\x00\x00" * 4
    wav_bytes = pcm_to_wav(pcm, 24000, 1)
    with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getframerate() == 24000
        assert wf.getsampwidth() == 2
        assert wf.getnframes() == 4


@override_settings(AI_MOCK=False)
def test_gemini_tts_missing_audio():
    client = FakeGeminiTTSClient(
        json_body={"steps": [{"type": "model_output", "content": []}]}
    )
    provider = GeminiTTSProvider(client=client)
    with pytest.raises(TTSSynthesisError):
        provider.synthesize("Bonjour")


@override_settings(AI_MOCK=False)
def test_gemini_tts_wraps_http_error():
    client = FakeGeminiTTSClient(status_code=404)
    provider = GeminiTTSProvider(client=client)
    with pytest.raises(TTSSynthesisError) as exc_info:
        provider.synthesize("Bonjour")
    assert exc_info.value.status_code == 404


def _gemini_wav_body():
    wav = b"RIFF" + b"\x00" * 16
    return {
        "steps": [
            {
                "type": "model_output",
                "content": [
                    {
                        "type": "audio",
                        "data": base64.b64encode(wav).decode(),
                        "sample_rate": 24000,
                        "channels": 1,
                    }
                ],
            }
        ]
    }


@override_settings(AI_MOCK=False)
def test_gemini_tts_retries_transient_429(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda seconds: None)

    class FlakyClient:
        def __init__(self):
            self.calls = 0

        def post(self, url, headers=None, json=None):
            self.calls += 1
            if self.calls < 3:
                return FakeHttpxResponse(status_code=429)
            return FakeHttpxResponse(json_body=_gemini_wav_body())

    client = FlakyClient()
    provider = GeminiTTSProvider(client=client)
    result = provider.synthesize("Bonjour")
    assert result.startswith(b"RIFF")
    assert client.calls == 3


@override_settings(AI_MOCK=False)
def test_gemini_tts_exhausts_retries_on_429(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda seconds: None)

    class Always429:
        def __init__(self):
            self.calls = 0

        def post(self, url, headers=None, json=None):
            self.calls += 1
            return FakeHttpxResponse(status_code=429)

    client = Always429()
    provider = GeminiTTSProvider(client=client)
    with pytest.raises(TTSSynthesisError) as exc_info:
        provider.synthesize("Bonjour")
    assert exc_info.value.status_code == 429
    assert client.calls == 4


@override_settings(AI_MOCK=False)
def test_gemini_tts_honors_retry_after(monkeypatch):
    sleeps = []
    monkeypatch.setattr("time.sleep", lambda seconds: sleeps.append(seconds))

    class RetryAfterThenSuccess:
        def __init__(self):
            self.calls = 0

        def post(self, url, headers=None, json=None):
            self.calls += 1
            if self.calls == 1:
                return FakeHttpxResponse(status_code=429, headers={"Retry-After": "7"})
            return FakeHttpxResponse(json_body=_gemini_wav_body())

    provider = GeminiTTSProvider(client=RetryAfterThenSuccess())
    assert provider.synthesize("Bonjour").startswith(b"RIFF")
    assert sleeps == [7.0]
