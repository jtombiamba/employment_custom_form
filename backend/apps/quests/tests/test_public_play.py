import pytest
from django.utils import timezone

from apps.quests.models import (
    Challenge,
    ChallengeOption,
    Playthrough,
    Quest,
    QuestVersion,
)
from apps.quests.tests.conftest import make_share_link


@pytest.fixture
def published_version(user):
    quest = Quest.objects.create(
        owner=user, title="Aventure", target_grade="CE1", subject="math"
    )
    version = QuestVersion.objects.create(
        quest=quest, status="published", published_at=timezone.now()
    )
    c1 = Challenge.objects.create(
        quest_version=version,
        order_index=0,
        input_type="number_pad",
        display_text="14 - 6 = ?",
        expected_answer="8",
        accepted_aliases=["8", "huit"],
        recognition_mode="numeric_digit",
        points=15,
    )
    Challenge.objects.create(
        quest_version=version,
        order_index=1,
        input_type="number_pad",
        display_text="5 + 5 = ?",
        expected_answer="10",
        recognition_mode="numeric_digit",
        points=15,
    )
    ChallengeOption.objects.create(challenge=c1, order_index=0, label="x", value="x")
    make_share_link(version, "123456", name="Léo")
    return version


@pytest.mark.django_db
class TestPublicQuest:
    def test_get_quest_by_pin(self, api_client, published_version):
        resp = api_client.get("/api/public/quests/123456/")
        assert resp.status_code == 200
        assert resp.data["title"] == "Aventure"
        assert resp.data["child_name"] == "Léo"
        assert resp.data["child_id"]
        assert len(resp.data["challenges"]) == 2

    def test_quest_does_not_leak_answers(self, api_client, published_version):
        resp = api_client.get("/api/public/quests/123456/")
        challenge = resp.data["challenges"][0]
        assert "expected_answer" not in challenge
        assert "accepted_aliases" not in challenge

    def test_unknown_pin_returns_404(self, api_client):
        assert api_client.get("/api/public/quests/000000/").status_code == 404

    def test_audio_key_is_resolved_to_url(self, api_client, published_version):
        challenge = published_version.challenges.first()
        challenge.audio_url = f"tts/{published_version.id}/{challenge.id}.mp3"
        challenge.hint_audio_url = f"tts/{published_version.id}/{challenge.id}-hint.mp3"
        challenge.save(update_fields=["audio_url", "hint_audio_url"])

        resp = api_client.get("/api/public/quests/123456/")
        served = resp.data["challenges"][0]

        assert served["audio_url"].endswith(
            f"/tts/{published_version.id}/{challenge.id}.mp3"
        )
        assert served["hint_audio_url"].endswith(
            f"/tts/{published_version.id}/{challenge.id}-hint.mp3"
        )

    def test_empty_audio_key_stays_empty(self, api_client, published_version):
        resp = api_client.get("/api/public/quests/123456/")
        challenge = resp.data["challenges"][0]
        assert challenge["audio_url"] == ""
        assert challenge["hint_audio_url"] == ""


@pytest.mark.django_db
class TestPublicPlaythrough:
    def test_full_playthrough_flow(self, api_client, published_version):
        pin = "123456"

        quest_resp = api_client.get(f"/api/public/quests/{pin}/")
        challenges = quest_resp.data["challenges"]

        start_resp = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        )
        assert start_resp.status_code == 200
        playthrough_id = start_resp.data["playthrough_id"]

        playthrough = Playthrough.objects.get(id=playthrough_id)
        assert playthrough.child_name == "Léo"
        assert playthrough.child_id is not None

        attempt_resp = api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            {"challenge_id": challenges[0]["id"], "answer": "8"},
            format="json",
        )
        assert attempt_resp.status_code == 200
        assert attempt_resp.data["is_correct"] is True
        assert attempt_resp.data["points_awarded"] == 15

        wrong_resp = api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            {"challenge_id": challenges[1]["id"], "answer": "99"},
            format="json",
        )
        assert wrong_resp.status_code == 200
        assert wrong_resp.data["is_correct"] is False
        assert wrong_resp.data["points_awarded"] == 0
        assert wrong_resp.data["correct_answer"] == "10"

        complete_resp = api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/complete/", format="json"
        )
        assert complete_resp.status_code == 200
        assert complete_resp.data["score"] == 15
        assert complete_resp.data["total_points"] == 30

    def test_numeric_alias_accepted(self, api_client, published_version):
        pin = "123456"
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        start_resp = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        )
        playthrough_id = start_resp.data["playthrough_id"]

        resp = api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            {"challenge_id": challenges[0]["id"], "answer": "huit"},
            format="json",
        )
        assert resp.status_code == 200
        assert resp.data["is_correct"] is True

    def test_completed_playthrough_rejects_attempts(
        self, api_client, published_version
    ):
        pin = "123456"
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        start_resp = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        )
        playthrough_id = start_resp.data["playthrough_id"]

        api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/complete/", format="json"
        )
        resp = api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            {"challenge_id": challenges[0]["id"], "answer": "8"},
            format="json",
        )
        assert resp.status_code == 403


@pytest.mark.django_db
class TestPublicAttemptSkip:
    def test_skip_records_skipped_attempt(self, api_client, published_version):
        pin = "123456"
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]

        resp = api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/skip/",
            {"challenge_id": challenges[0]["id"]},
            format="json",
        )
        assert resp.status_code == 200
        assert resp.data["skipped"] is True
        assert resp.data["points_awarded"] == 0
        assert resp.data["correct_answer"] == "8"
        assert resp.data["score"] == 0

        playthrough = Playthrough.objects.get(id=playthrough_id)
        attempt = playthrough.attempts.get(challenge_id=challenges[0]["id"])
        assert attempt.skipped is True
        assert attempt.is_correct is False

    def test_skip_rejected_when_completed(self, api_client, published_version):
        pin = "123456"
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]

        api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/complete/", format="json"
        )
        resp = api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/skip/",
            {"challenge_id": challenges[0]["id"]},
            format="json",
        )
        assert resp.status_code == 403

    def test_skip_unknown_challenge_returns_404(self, api_client, published_version):
        pin = "123456"
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]

        resp = api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/skip/",
            {"challenge_id": "00000000-0000-0000-0000-000000000000"},
            format="json",
        )
        assert resp.status_code == 404


@pytest.mark.django_db
class TestGrading:
    def test_grade_answer_numeric_normalization(self, user):
        quest = Quest.objects.create(owner=user, title="Q")
        version = QuestVersion.objects.create(quest=quest)
        challenge = Challenge.objects.create(
            quest_version=version,
            order_index=0,
            input_type="number_pad",
            expected_answer="8",
            recognition_mode="numeric_digit",
        )
        from apps.quests.services.grading import grade_answer

        assert grade_answer(challenge, "8") is True
        assert grade_answer(challenge, "08") is True
        assert grade_answer(challenge, "8,0") is True
        assert grade_answer(challenge, "9") is False

    def test_grade_answer_word_match(self, user):
        quest = Quest.objects.create(owner=user, title="Q")
        version = QuestVersion.objects.create(quest=quest)
        challenge = Challenge.objects.create(
            quest_version=version,
            order_index=0,
            input_type="handwriting_pad",
            expected_answer="chat",
            accepted_aliases=["le chat"],
            recognition_mode="word_text",
        )
        from apps.quests.services.grading import grade_answer

        assert grade_answer(challenge, "Chat") is True
        assert grade_answer(challenge, "le chat") is True
        assert grade_answer(challenge, "chien") is False

    def test_retry_count_increments(self, api_client, published_version):
        pin = "123456"
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]

        api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            {"challenge_id": challenges[0]["id"], "answer": "1"},
            format="json",
        )
        api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            {"challenge_id": challenges[0]["id"], "answer": "8"},
            format="json",
        )

        playthrough = Playthrough.objects.get(id=playthrough_id)
        attempts = list(playthrough.attempts.all())
        assert len(attempts) == 2
        assert attempts[1].retry_count == 1
