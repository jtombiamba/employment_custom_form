"""End-to-end tests that a runtime override changes the model providers use."""

import json

import pytest
from django.test import override_settings

from apps.aisettings.services.resolver import clear_model_cache
from apps.quests.services.providers.qwen import QwenTextProvider


class _Store:
    def __init__(self, data):
        self.data = data

    def get(self, name):
        return self.data.get(name)


class _Message:
    def __init__(self, content):
        self.content = content


class _Choice:
    def __init__(self, content):
        self.message = _Message(content)


class _Response:
    def __init__(self, content):
        self.choices = [_Choice(content)]


class _Completions:
    def __init__(self):
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return _Response(json.dumps({"challenges": [{"subject": "math"}]}))


class _Chat:
    def __init__(self):
        self.completions = _Completions()


class _Client:
    def __init__(self):
        self.chat = _Chat()
        self.completions = self.chat.completions


@pytest.fixture
def client():
    return _Client()


@override_settings(AI_MOCK=False, RUNTIME_CONFIG_ENABLED=True, QWEN_MODEL="qwen-plus")
def test_text_provider_uses_redis_override(client, monkeypatch):
    monkeypatch.setattr(
        "apps.aisettings.services.resolver.get_runtime_store",
        lambda: _Store({"text:qwen": "qwen-flash"}),
    )
    clear_model_cache()

    QwenTextProvider(client=client).generate_challenges(
        grade="CP", subject="math", topic="", count=1
    )

    assert client.completions.kwargs["model"] == "qwen-flash"


@override_settings(AI_MOCK=False, RUNTIME_CONFIG_ENABLED=True, QWEN_MODEL="qwen-plus")
def test_text_provider_falls_back_to_default(client, monkeypatch):
    monkeypatch.setattr(
        "apps.aisettings.services.resolver.get_runtime_store",
        lambda: _Store({}),
    )
    clear_model_cache()

    QwenTextProvider(client=client).generate_challenges(
        grade="CP", subject="math", topic="", count=1
    )

    assert client.completions.kwargs["model"] == "qwen-plus"
