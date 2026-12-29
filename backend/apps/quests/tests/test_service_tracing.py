"""Tests for the service-layer span instrumentation on the hot paths."""

import pytest
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from apps.quests.models import Challenge, Playthrough, Quest, QuestVersion
from apps.quests.services.ai import generate_challenges
from apps.quests.services.attempts import submit_attempt
from apps.quests.services.grading import grade_answer


@pytest.fixture
def span_exporter(monkeypatch):
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("test-tracer")
    monkeypatch.setattr("config.tracing._SERVICE_TRACER", tracer)
    return exporter


def _attrs(span):
    return dict(span.attributes)


def test_grade_answer_emits_service_span(span_exporter):
    challenge = Challenge(
        input_type="number_pad",
        recognition_mode="numeric_digit",
        expected_answer="8",
        accepted_aliases=[],
    )

    assert grade_answer(challenge, "8") is True

    spans = span_exporter.get_finished_spans()
    assert [s.name for s in spans] == ["service.grade_answer"]
    attrs = _attrs(spans[0])
    assert attrs["service.input_type"] == "number_pad"
    assert attrs["service.recognition_mode"] == "numeric_digit"
    assert attrs["service.is_correct"] is True
    assert "service.duration_ms" in attrs


def test_generate_challenges_emits_service_span(span_exporter):
    result = generate_challenges(grade="CP", subject="math", topic="", count=2)

    assert len(result.challenges) == 2

    spans = span_exporter.get_finished_spans()
    span = next(s for s in spans if s.name == "service.generate_challenges")
    attrs = _attrs(span)
    assert attrs["service.provider"] == "mock"
    assert attrs["service.grade"] == "CP"
    assert attrs["service.subject"] == "math"
    assert attrs["service.count"] == 2
    assert attrs["service.challenges"] == 2


@pytest.mark.django_db
def test_submit_attempt_emits_service_span(span_exporter, user):
    quest = Quest.objects.create(owner=user, title="Q", target_grade="CE1")
    version = QuestVersion.objects.create(quest=quest)
    challenge = Challenge.objects.create(
        quest_version=version,
        order_index=0,
        input_type="number_pad",
        expected_answer="8",
        recognition_mode="numeric_digit",
        points=15,
    )
    playthrough = Playthrough.objects.create(
        quest=quest, quest_version=version, child_name="Léo"
    )

    result = submit_attempt(
        playthrough=playthrough, challenge=challenge, answer="8", image=None
    )

    assert result["is_correct"] is True

    spans = span_exporter.get_finished_spans()
    span = next(s for s in spans if s.name == "service.submit_attempt")
    attrs = _attrs(span)
    assert attrs["service.challenge_id"] == str(challenge.id)
    assert attrs["service.input_type"] == "number_pad"
    assert attrs["service.is_correct"] is True
    assert attrs["service.points"] == 15


@pytest.mark.django_db
def test_submit_attempt_marks_span_error_on_failure(span_exporter, user):
    quest = Quest.objects.create(owner=user, title="Q", target_grade="CE1")
    version = QuestVersion.objects.create(quest=quest)
    challenge = Challenge.objects.create(
        quest_version=version,
        order_index=0,
        input_type="handwriting_pad",
        expected_answer="chat",
        recognition_mode="word_text",
    )
    playthrough = Playthrough.objects.create(
        quest=quest, quest_version=version, child_name="Léo"
    )

    from apps.quests.services.errors import ImageRequiredError

    with pytest.raises(ImageRequiredError):
        submit_attempt(
            playthrough=playthrough, challenge=challenge, answer="", image=None
        )

    spans = span_exporter.get_finished_spans()
    span = next(s for s in spans if s.name == "service.submit_attempt")
    assert span.status.status_code.name == "ERROR"
