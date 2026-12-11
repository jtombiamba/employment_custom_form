import os

import pytest

from apps.quests.models import Challenge, Quest


@pytest.fixture
def quest_with_challenge(user):
    quest = Quest.objects.create(owner=user, title="À publier", target_grade="CE1")
    Challenge.objects.create(
        quest=quest,
        order_index=0,
        input_type="number_pad",
        display_text="8 + 5 = ?",
        spoken_text="Huit plus cinq égale quoi ?",
        expected_answer="13",
        recognition_mode="numeric_digit",
    )
    return quest


@pytest.mark.django_db
class TestPublishQuest:
    def test_publish_sets_status_and_pin(self, auth_client, quest_with_challenge):
        quest = quest_with_challenge
        resp = auth_client.post(f"/api/quests/{quest.id}/publish/")
        assert resp.status_code == 200
        assert resp.data["status"] == "published"
        assert resp.data["share_pin"]

        quest.refresh_from_db()
        assert quest.status == "published"
        assert quest.published_at is not None
        assert len(quest.share_pin) == 6

    def test_publish_skips_audio_without_tts(self, auth_client, quest_with_challenge):
        quest = quest_with_challenge
        resp = auth_client.post(f"/api/quests/{quest.id}/publish/")
        assert resp.status_code == 200

        challenge = quest.challenges.first()
        challenge.refresh_from_db()
        assert challenge.audio_url == ""

    def test_publish_generates_audio_when_tts_available(
        self, auth_client, quest_with_challenge, monkeypatch
    ):
        from apps.quests import tasks

        monkeypatch.setattr(tasks, "synthesize", lambda text: b"fake-mp3")

        quest = quest_with_challenge
        resp = auth_client.post(f"/api/quests/{quest.id}/publish/")
        assert resp.status_code == 200

        challenge = quest.challenges.first()
        challenge.refresh_from_db()
        assert challenge.audio_url.startswith("/media/tts/")

        # Audio file was written to the (file-system) test storage
        path = os.path.join(
            "/tmp/quests-test-media", "tts", str(quest.id), f"{challenge.id}.mp3"
        )
        assert os.path.exists(path)

    def test_non_owner_cannot_publish(self, other_client, quest_with_challenge):
        resp = other_client.post(f"/api/quests/{quest_with_challenge.id}/publish/")
        assert resp.status_code == 404
