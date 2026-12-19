from django.test import override_settings

from apps.quests.services import ai as ai_module


def test_retrieve_context_skips_mock():
    assert ai_module._retrieve_context("mock", "CP", "math", "x") == []


@override_settings(AI_RAG_ENABLED=True)
def test_retrieve_context_delegates_when_enabled(monkeypatch):
    monkeypatch.setattr(ai_module, "retrieve_context", lambda **kwargs: ["ctx"])
    assert ai_module._retrieve_context("qwen", "CP", "math", "x") == ["ctx"]


@override_settings(AI_RAG_ENABLED=True)
def test_retrieve_context_swallows_errors(monkeypatch):
    def boom(**kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(ai_module, "retrieve_context", boom)
    assert ai_module._retrieve_context("qwen", "CP", "math", "x") == []


@override_settings(AI_RAG_ENABLED=False)
def test_retrieve_context_returns_empty_when_disabled(monkeypatch):
    monkeypatch.setattr(ai_module, "retrieve_context", lambda **kwargs: ["ctx"])
    assert ai_module._retrieve_context("qwen", "CP", "math", "x") == []
