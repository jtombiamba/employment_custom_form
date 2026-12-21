import pytest
from django.core import mail

from apps.jobs import service
from apps.jobs.models import Job
from apps.quests import selectors, tasks
from apps.quests.models import Challenge, Quest, QuestVersion
from apps.quests.services.providers.base import TTSSynthesisError
from apps.quests.services.usage import Usage


@pytest.fixture
def version_with_challenges(user):
    quest = Quest.objects.create(owner=user, title="Les maths", target_grade="CE1")
    version = QuestVersion.objects.create(quest=quest)
    for i in range(2):
        Challenge.objects.create(
            quest_version=version,
            order_index=i,
            input_type="number_pad",
            display_text=f"{i} + 1 = ?",
            spoken_text=f"{i} plus un",
            hint_text="Compte sur tes doigts",
            expected_answer=str(i + 1),
        )
    return version


def _run_audio_job(challenge, *, max_attempts=5):
    job = service.enqueue(
        "quests.generate_challenge_audio",
        {"challenge_id": str(challenge.id)},
        max_attempts=max_attempts,
    )
    return service.run_job(job.id)


def _fake_synth(monkeypatch):
    monkeypatch.setattr(
        tasks,
        "synthesize",
        lambda text: (b"fake-mp3", Usage(estimated_chars=len(text))),
    )


@pytest.mark.django_db
class TestTtsCompletionNotification:
    def test_notification_enqueued_once_when_last_challenge_finishes(
        self, version_with_challenges, monkeypatch
    ):
        _fake_synth(monkeypatch)
        for challenge in version_with_challenges.challenges.all():
            _run_audio_job(challenge)

        assert selectors.version_has_pending_audio(version_with_challenges.id) is False
        notify = Job.objects.filter(name="quests.notify_tts_complete")
        assert notify.count() == 1
        assert notify.first().dedupe_key == f"tts_complete:{version_with_challenges.id}"

    def test_email_sent_to_owner(self, version_with_challenges, monkeypatch):
        _fake_synth(monkeypatch)
        for challenge in version_with_challenges.challenges.all():
            _run_audio_job(challenge)

        notify = Job.objects.get(name="quests.notify_tts_complete")
        service.run_job(notify.id)

        assert len(mail.outbox) == 1
        message = mail.outbox[0]
        assert message.to == ["parent@example.com"]
        assert "Les maths" in message.subject
        assert "Narration terminée" in message.body

    def test_partial_failure_notifies_with_summary(
        self, version_with_challenges, monkeypatch
    ):
        def boom(text):
            raise TTSSynthesisError("provider down")

        first, second = list(version_with_challenges.challenges.all())

        monkeypatch.setattr(tasks, "synthesize", boom)
        _run_audio_job(first, max_attempts=1)

        first.refresh_from_db()
        assert first.audio_status == "failed"
        assert Job.objects.filter(name="quests.notify_tts_complete").count() == 0

        _fake_synth(monkeypatch)
        _run_audio_job(second)

        notify = Job.objects.get(name="quests.notify_tts_complete")
        service.run_job(notify.id)

        message = mail.outbox[0]
        assert "erreurs" in message.subject
        assert "en échec" in message.body

    def test_no_notification_while_challenge_pending(
        self, version_with_challenges, monkeypatch
    ):
        _fake_synth(monkeypatch)
        first, _second = list(version_with_challenges.challenges.all())
        _run_audio_job(first)

        assert Job.objects.filter(name="quests.notify_tts_complete").count() == 0
