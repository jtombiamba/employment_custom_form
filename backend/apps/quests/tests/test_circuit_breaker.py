import time

import pytest
from django.test import override_settings

from apps.quests.services.providers.base import (
    CircuitOpenError,
    HandwritingRecognitionError,
    QuestGenerationError,
    TTSSynthesisError,
    TTSUnavailable,
)
from apps.quests.services.providers.breaker import (
    CircuitBreaker,
    get_breaker,
    reset_breakers,
)


class _Err(Exception):
    def __init__(self, status_code=None):
        self.status_code = status_code


def _raise(status_code=None):
    def _inner():
        raise _Err(status_code)

    return _inner


def test_breaker_opens_after_threshold():
    breaker = CircuitBreaker("t/x", failure_threshold=3, cooldown_seconds=60)
    for _ in range(3):
        with pytest.raises(_Err):
            breaker.call(_raise(status_code=503))
    with pytest.raises(CircuitOpenError):
        breaker.call(_raise(status_code=503))


def test_breaker_does_not_trip_on_client_error():
    breaker = CircuitBreaker("t/x", failure_threshold=3, cooldown_seconds=60)
    for _ in range(5):
        with pytest.raises(_Err):
            breaker.call(_raise(status_code=400))
    assert breaker.call(lambda: "ok") == "ok"


def test_breaker_resets_after_success():
    breaker = CircuitBreaker("t/x", failure_threshold=3, cooldown_seconds=60)
    for _ in range(2):
        with pytest.raises(_Err):
            breaker.call(_raise(status_code=503))
    breaker.call(lambda: "ok")
    for _ in range(2):
        with pytest.raises(_Err):
            breaker.call(_raise(status_code=503))
    assert breaker.call(lambda: "ok") == "ok"


def test_breaker_half_open_allows_probe():
    breaker = CircuitBreaker("t/x", failure_threshold=2, cooldown_seconds=60)
    for _ in range(2):
        with pytest.raises(_Err):
            breaker.call(_raise(status_code=503))
    with pytest.raises(CircuitOpenError):
        breaker.call(lambda: "ok")

    breaker._opened_at = time.monotonic() - 61
    assert breaker.call(lambda: "ok") == "ok"


@override_settings(AI_CIRCUIT_BREAKER_ENABLED=False)
def test_get_breaker_disabled_returns_none():
    assert get_breaker("text", "qwen") is None


@override_settings(
    AI_CIRCUIT_BREAKER_FAILURE_THRESHOLD_TTS=10,
    AI_CIRCUIT_BREAKER_COOLDOWN_SECONDS_TTS=30,
)
def test_get_breaker_uses_tts_specific_threshold():
    reset_breakers()
    breaker = get_breaker("tts", "gemini")
    assert breaker.failure_threshold == 10
    assert breaker.cooldown_seconds == 30


def test_get_breaker_uses_global_threshold_for_other_capabilities():
    reset_breakers()
    breaker = get_breaker("text", "qwen")
    assert breaker.failure_threshold == 5
    assert breaker.cooldown_seconds == 60


def _opened_breaker(key="x"):
    breaker = CircuitBreaker(key, failure_threshold=1, cooldown_seconds=60)
    breaker.record_failure()
    return breaker


class _NoProvider:
    def generate_challenges(self, **kwargs):
        raise AssertionError("provider must not be called while open")

    def recognize(self, *args, **kwargs):
        raise AssertionError("provider must not be called while open")

    def synthesize(self, text):
        raise AssertionError("provider must not be called while open")


def test_text_generation_blocked_by_open_circuit(monkeypatch):
    from apps.quests.services import ai as ai_module

    monkeypatch.setattr(ai_module, "provider_name", lambda cap: "qwen")
    monkeypatch.setattr(ai_module, "get_breaker", lambda cap, prov: _opened_breaker())
    monkeypatch.setattr(ai_module, "get_provider", lambda cap: _NoProvider())

    with pytest.raises(QuestGenerationError):
        ai_module.generate_challenges(grade="CP", subject="math", topic="", count=1)


def test_vision_blocked_by_open_circuit(monkeypatch):
    from apps.quests.services import recognize as rec_module

    monkeypatch.setattr(rec_module, "provider_name", lambda cap: "qwen")
    monkeypatch.setattr(rec_module, "get_breaker", lambda cap, prov: _opened_breaker())
    monkeypatch.setattr(rec_module, "get_provider", lambda cap: _NoProvider())

    with pytest.raises(HandwritingRecognitionError):
        rec_module.recognize(
            b"img", recognition_mode="word_text", expected_answer="chat"
        )


def test_tts_blocked_by_open_circuit_fails(monkeypatch):
    from apps.quests.services import tts as tts_module

    monkeypatch.setattr(tts_module, "tts_available", lambda: True)
    monkeypatch.setattr(tts_module, "provider_name", lambda cap: "qwen")
    monkeypatch.setattr(tts_module, "get_breaker", lambda cap, prov: _opened_breaker())

    with pytest.raises(TTSSynthesisError):
        tts_module.synthesize("Bonjour")


@override_settings(AI_CIRCUIT_OPEN_ACTION_TTS="skip")
def test_tts_blocked_by_open_circuit_skips(monkeypatch):
    from apps.quests.services import tts as tts_module

    monkeypatch.setattr(tts_module, "tts_available", lambda: True)
    monkeypatch.setattr(tts_module, "provider_name", lambda cap: "qwen")
    monkeypatch.setattr(tts_module, "get_breaker", lambda cap, prov: _opened_breaker())

    with pytest.raises(TTSUnavailable):
        tts_module.synthesize("Bonjour")
