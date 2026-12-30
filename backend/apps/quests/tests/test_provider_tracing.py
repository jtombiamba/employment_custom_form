"""Tests for the AI provider call span instrumentation."""

import json

import openai
import pytest
from django.test import override_settings
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.trace import StatusCode

from apps.quests.services.providers.base import QuestGenerationError
from apps.quests.services.providers.qwen import QwenTextProvider


@pytest.fixture
def span_exporter(monkeypatch):
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("test-tracer")
    monkeypatch.setattr("apps.quests.services.providers.tracing._TRACER", tracer)
    return exporter


class _FakeMessage:
    def __init__(self, content):
        self.content = content


class _FakeChoice:
    def __init__(self, content):
        self.message = _FakeMessage(content)


class _FakeUsage:
    prompt_tokens = 10
    completion_tokens = 5


class _FakeResponse:
    def __init__(self, content):
        self.choices = [_FakeChoice(content)]
        self.usage = _FakeUsage()


class _FakeCompletions:
    def __init__(self, response):
        self._response = response

    def create(self, **kwargs):
        return self._response


class _FakeChat:
    def __init__(self, response):
        self.completions = _FakeCompletions(response)


class _FakeClient:
    def __init__(self, response):
        self.chat = _FakeChat(response)


class _RaisingCompletions:
    def __init__(self, exc):
        self._exc = exc

    def create(self, **kwargs):
        raise self._exc


class _RaisingChat:
    def __init__(self, exc):
        self.completions = _RaisingCompletions(exc)


class _RaisingClient:
    def __init__(self, exc):
        self.chat = _RaisingChat(exc)


@override_settings(QWEN_MODEL="qwen-plus")
def test_successful_call_emits_ai_span(span_exporter):
    client = _FakeClient(
        _FakeResponse(json.dumps({"challenges": [{"subject": "math"}]}))
    )
    result = QwenTextProvider(client=client).generate_challenges(
        grade="CP", subject="math", topic="", count=1
    )
    assert result.challenges == [{"subject": "math"}]

    spans = span_exporter.get_finished_spans()
    assert len(spans) == 1
    span = spans[0]
    assert span.name == "ai.text.call"
    attrs = dict(span.attributes)
    assert attrs["ai.provider"] == "qwen"
    assert attrs["ai.capability"] == "text"
    assert attrs["ai.model"] == "qwen-plus"
    assert attrs["ai.status"] == "ok"
    assert attrs["ai.prompt_tokens"] == 10
    assert attrs["ai.completion_tokens"] == 5
    assert "ai.duration_ms" in attrs
    assert "ai.error_type" not in attrs


@override_settings(QWEN_MODEL="qwen-plus")
def test_failed_call_marks_span_error(span_exporter):
    exc = openai.OpenAIError("rate limited")
    exc.status_code = 429
    client = _RaisingClient(exc)

    with pytest.raises(QuestGenerationError):
        QwenTextProvider(client=client).generate_challenges(
            grade="CP", subject="math", topic="", count=1
        )

    spans = span_exporter.get_finished_spans()
    assert len(spans) == 1
    span = spans[0]
    attrs = dict(span.attributes)
    assert attrs["ai.provider"] == "qwen"
    assert attrs["ai.status"] == "error"
    assert attrs["ai.error_type"] == "QuestGenerationError"
    assert attrs["ai.status_code"] == 429
    assert span.status.status_code == StatusCode.ERROR


@override_settings(QWEN_MODEL="qwen-plus")
def test_span_records_correlation_id(span_exporter):
    from django_guid import clear_guid, set_guid

    set_guid("corr-123")
    try:
        client = _FakeClient(
            _FakeResponse(json.dumps({"challenges": [{"subject": "math"}]}))
        )
        QwenTextProvider(client=client).generate_challenges(
            grade="CP", subject="math", topic="", count=1
        )
    finally:
        clear_guid()

    span = span_exporter.get_finished_spans()[0]
    assert dict(span.attributes)["correlation_id"] == "corr-123"
