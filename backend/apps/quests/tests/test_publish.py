import os

import pytest

from apps.jobs import service
from apps.jobs.models import Job
from apps.quests.models import Challenge, Quest, QuestVersion


@pytest.fixture
def draft_version(user):
    quest = Quest.objects.create(owner=user, title="À publier", target_grade="CE1")
    version = QuestVersion.objects.create(quest=quest)
    Challenge.objects.create(
        quest_version=version,
        order_index=0,
        input_type="number_pad",
        display_text="8 + 5 = ?",
        spoken_text="Huit plus cinq égale quoi ?",
        hint_text="Pense à compter sur tes doigts.",
        expected_answer="13",
        recognition_mode="numeric_digit",
    )
    return version


def publish_url(version):
    return f"/api/quests/{version.quest_id}/versions/{version.id}/publish/"


@pytest.mark.django_db
class TestPublishQuest:
    def test_publish_sets_status_and_pin(self, auth_client, draft_version):
        version = draft_version
        resp = auth_client.post(publish_url(version))
        assert resp.status_code == 200
        assert resp.data["status"] == "published"
        assert resp.data["share_pin"]

        version.refresh_from_db()
        quest = version.quest
        assert version.status == "published"
        assert version.published_at is not None
        assert len(version.share_pin) == 6
        assert quest.status == "published"
        assert quest.published_at is not None

    def test_publish_enqueues_audio_job_per_challenge(self, auth_client, draft_version):
        resp = auth_client.post(publish_url(draft_version))
        assert resp.status_code == 200

        jobs = Job.objects.filter(name="quests.generate_challenge_audio")
        challenge_ids = list(draft_version.challenges.values_list("id", flat=True))
        assert jobs.count() == len(challenge_ids)
        assert {job.payload["challenge_id"] for job in jobs} == {
            str(c) for c in challenge_ids
        }
        assert all(job.max_attempts == 10 for job in jobs)

    def test_audio_job_skips_without_tts(self, auth_client, draft_version):
        resp = auth_client.post(publish_url(draft_version))
        assert resp.status_code == 200

        job = Job.objects.get(name="quests.generate_challenge_audio")
        service.run_job(job.id)

        challenge = draft_version.challenges.first()
        challenge.refresh_from_db()
        assert challenge.audio_url == ""
        assert challenge.hint_audio_url == ""

    def test_audio_job_generates_audio_when_tts_available(
        self, auth_client, draft_version, monkeypatch
    ):
        from apps.quests import tasks
        from apps.quests.services.usage import Usage

        monkeypatch.setattr(
            tasks,
            "synthesize",
            lambda text: (b"fake-mp3", Usage(estimated_chars=len(text))),
        )

        resp = auth_client.post(publish_url(draft_version))
        assert resp.status_code == 200

        job = Job.objects.get(name="quests.generate_challenge_audio")
        service.run_job(job.id)

        challenge = draft_version.challenges.first()
        challenge.refresh_from_db()
        assert challenge.audio_url == f"tts/{draft_version.id}/{challenge.id}.mp3"

        path = os.path.join(
            "/tmp/quests-test-media",
            "tts",
            str(draft_version.id),
            f"{challenge.id}.mp3",
        )
        assert os.path.exists(path)

    def test_audio_job_generates_hint_audio_when_tts_available(
        self, auth_client, draft_version, monkeypatch
    ):
        from apps.quests import tasks
        from apps.quests.services.usage import Usage

        monkeypatch.setattr(
            tasks,
            "synthesize",
            lambda text: (b"fake-mp3", Usage(estimated_chars=len(text))),
        )

        resp = auth_client.post(publish_url(draft_version))
        assert resp.status_code == 200

        job = Job.objects.get(name="quests.generate_challenge_audio")
        service.run_job(job.id)

        challenge = draft_version.challenges.first()
        challenge.refresh_from_db()
        assert (
            challenge.hint_audio_url
            == f"tts/{draft_version.id}/{challenge.id}-hint.mp3"
        )

        path = os.path.join(
            "/tmp/quests-test-media",
            "tts",
            str(draft_version.id),
            f"{challenge.id}-hint.mp3",
        )
        assert os.path.exists(path)

    def test_publish_non_draft_denied(self, auth_client, draft_version):
        version = draft_version
        version.status = "published"
        version.save()
        resp = auth_client.post(publish_url(version))
        assert resp.status_code == 403

    def test_non_owner_cannot_publish(self, other_client, draft_version):
        resp = other_client.post(publish_url(draft_version))
        assert resp.status_code == 404
