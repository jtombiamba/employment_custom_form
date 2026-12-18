import pytest

from apps.quests.services import tts as tts_module
from apps.quests.services.providers.base import TTSSynthesisError, TTSUnavailable


def test_synthesize_raises_tts_unavailable_when_mock(monkeypatch):
    monkeypatch.setattr(tts_module, "tts_available", lambda: False)
    with pytest.raises(TTSUnavailable):
        tts_module.synthesize("Bonjour")


def test_synthesize_and_store_skips_on_tts_unavailable(monkeypatch):
    from apps.quests.services.usage import Usage
    from apps.quests.tasks import _synthesize_and_store

    def boom(text):
        raise TTSUnavailable("TTS indisponible (mode mock)")

    monkeypatch.setattr("apps.quests.tasks.synthesize", boom)
    assert _synthesize_and_store("Bonjour", "tts/x.mp3") == ("", Usage())


def test_synthesize_and_store_propagates_transient_error(monkeypatch):
    from apps.quests.tasks import _synthesize_and_store

    def boom(text):
        raise TTSSynthesisError("rate limited", status_code=429)

    monkeypatch.setattr("apps.quests.tasks.synthesize", boom)
    with pytest.raises(TTSSynthesisError):
        _synthesize_and_store("Bonjour", "tts/x.mp3")


@pytest.mark.django_db
def test_transient_tts_failure_retries_job(user, monkeypatch):
    from apps.jobs import service
    from apps.quests import tasks
    from apps.quests.models import Challenge, Quest, QuestVersion

    quest = Quest.objects.create(owner=user, title="Q")
    version = QuestVersion.objects.create(quest=quest)
    challenge = Challenge.objects.create(
        quest_version=version,
        order_index=0,
        input_type="number_pad",
        display_text="8 + 5 = ?",
        spoken_text="Huit plus cinq",
        expected_answer="13",
    )

    def boom(text):
        raise TTSSynthesisError("rate limited", status_code=429)

    monkeypatch.setattr(tasks, "synthesize", boom)
    job = service.enqueue(
        "quests.generate_challenge_audio", {"challenge_id": str(challenge.id)}
    )

    service.run_job(job.id)

    job.refresh_from_db()
    assert job.status == "pending"
    assert job.attempts == 1
    assert "rate limited" in job.last_error
