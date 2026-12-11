import json

import pytest
from django.test import override_settings

from apps.quests.services.providers import get_provider, provider_name
from apps.quests.services.providers.base import TTSSynthesisError
from apps.quests.services.providers.gemini import (
    GeminiTextProvider,
    GeminiVisionProvider,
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


class FakeMessage:
    def __init__(self, content):
        self.content = content


class FakeChatResponse:
    def __init__(self, content):
        self.choices = [type("Choice", (), {"message": FakeMessage(content)})()]


class FakePostResponse:
    def __init__(self, content):
        self.content = content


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
    def __init__(self, chat_content=None, post_content=b""):
        self.chat_response = FakeChatResponse(chat_content)
        self.chat = FakeChat(self)
        self.chat_kwargs = None
        self.post_calls = []
        self._post_content = post_content

    def post(self, path, body=None, cast_to=None):
        self.post_calls.append({"path": path, "body": body, "cast_to": cast_to})
        return FakePostResponse(self._post_content)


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
    assert result == [{"subject": "math"}]

    kwargs = client.chat_kwargs
    assert kwargs["model"] == "gemini-2.5-flash-lite"
    messages = kwargs["messages"]
    assert messages[0]["role"] == "system"
    assert messages[1]["role"] == "user"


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
    assert result == [{"subject": "math"}]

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


@override_settings(AI_MOCK=False, QWEN_TTS_MODEL="cosyvoice-v2")
def test_qwen_tts_request_shape():
    client = FakeOpenAI(post_content=b"fake-mp3")
    result = QwenTTSProvider(client=client).synthesize("Bonjour")
    assert result == b"fake-mp3"

    call = client.post_calls[0]
    assert call["path"] == "/audio/speech"
    assert call["body"]["model"] == "cosyvoice-v2"
    assert call["body"]["input"] == {"text": "Bonjour"}
    assert call["body"]["parameters"]["language"] == "fr-FR"
    assert call["cast_to"] is not None


@override_settings(AI_MOCK=False, QWEN_TTS_MODEL="cosyvoice-v2")
def test_qwen_tts_wraps_unexpected_error():
    class RaisingClient:
        def post(self, *args, **kwargs):
            raise TypeError(
                "SyncAPIClient.post() missing 1 required keyword-only argument: 'cast_to'"
            )

    provider = QwenTTSProvider(client=RaisingClient())
    with pytest.raises(TTSSynthesisError):
        provider.synthesize("Bonjour")
