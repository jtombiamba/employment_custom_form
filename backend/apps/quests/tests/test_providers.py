import json

from django.test import override_settings

from apps.quests.services.providers import get_provider, provider_name
from apps.quests.services.providers.gemini import (
    GeminiTextProvider,
    GeminiVisionProvider,
)
from apps.quests.services.providers.mock import MockTextProvider
from apps.quests.services.providers.qwen import QwenTTSProvider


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


class FakeResponse:
    def __init__(self, status, payload):
        self.status = status
        self.data = json.dumps(payload).encode()


class FakePool:
    def __init__(self):
        self.requests = []

    def request(self, method, url, body=None, headers=None, timeout=None):
        self.requests.append(
            {"method": method, "url": url, "body": body, "headers": headers}
        )
        return FakeResponse(200, self.payload)

    def __call__(self):
        return self


@override_settings(
    AI_MOCK=False,
    GEMINI_MODEL="gemini-2.5-flash-lite",
    GEMINI_VL_MODEL="gemini-2.5-flash-lite",
    GEMINI_BASE_URL="https://example.invalid/v1beta",
    GEMINI_API_KEY="test-key",
)
def test_gemini_text_request_shape(monkeypatch):
    pool = FakePool()
    pool.payload = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {"text": json.dumps({"challenges": [{"subject": "math"}]})}
                    ]
                }
            }
        ]
    }
    monkeypatch.setattr("urllib3.PoolManager", lambda *a, **k: pool)

    result = GeminiTextProvider().generate_challenges(
        grade="CP", subject="math", topic="", count=1
    )
    assert result == [{"subject": "math"}]

    req = pool.requests[0]
    assert req["url"].endswith("/models/gemini-2.5-flash-lite:generateContent")
    assert req["headers"]["x-goog-api-key"] == "test-key"
    body = json.loads(req["body"])
    assert body["generationConfig"]["responseMimeType"] == "application/json"
    assert "systemInstruction" in body


@override_settings(
    AI_MOCK=False,
    GEMINI_VL_MODEL="gemini-2.5-flash-lite",
    GEMINI_BASE_URL="https://example.invalid/v1beta",
    GEMINI_API_KEY="test-key",
)
def test_gemini_vision_request_shape(monkeypatch):
    pool = FakePool()
    pool.payload = {"candidates": [{"content": {"parts": [{"text": "chat\n"}]}}]}
    monkeypatch.setattr("urllib3.PoolManager", lambda *a, **k: pool)

    result = GeminiVisionProvider().recognize(
        b"\x89PNG", recognition_mode="word_text", expected_answer="chat"
    )
    assert result == {"transcribed_text": "chat", "confidence": 1.0}

    req = pool.requests[0]
    assert req["url"].endswith("/models/gemini-2.5-flash-lite:generateContent")
    body = json.loads(req["body"])
    parts = body["contents"][0]["parts"]
    assert parts[0]["inlineData"]["mimeType"] == "image/png"
    assert parts[0]["inlineData"]["data"]
