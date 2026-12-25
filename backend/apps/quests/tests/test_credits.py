import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.quests.models import Challenge, Quest, QuestVersion
from apps.quests.services.providers.base import QuestGenerationError
from apps.quests.tests.conftest import make_share_link


@pytest.fixture
def handwriting_version(user):
    quest = Quest.objects.create(owner=user, title="Écriture", target_grade="CP")
    version = QuestVersion.objects.create(
        quest=quest,
        status="published",
        published_at=timezone.now(),
    )
    Challenge.objects.create(
        quest_version=version,
        order_index=0,
        input_type="handwriting_pad",
        subject="reading",
        topic="orthographe",
        display_text="Écris le mot « chat »",
        expected_answer="chat",
        recognition_mode="word_text",
        points=15,
    )
    make_share_link(version, "999001")
    return version


@pytest.mark.django_db
class TestQuestCreationCredits:
    def test_create_quest_decrements_credits(self, auth_client, user):
        resp = auth_client.post("/api/quests/", {"title": "Q"}, format="json")
        assert resp.status_code == 201
        user.refresh_from_db()
        assert user.credits == 99

    def test_create_quest_without_credits_returns_402(self, auth_client, user):
        user.credits = 0
        user.save(update_fields=["credits"])
        resp = auth_client.post("/api/quests/", {"title": "Q"}, format="json")
        assert resp.status_code == 402
        assert resp.data["code"] == "NO_CREDITS"


@pytest.mark.django_db
class TestQuestGenerateCredits:
    def test_generate_decrements_credits(self, auth_client, user):
        resp = auth_client.post(
            "/api/quests/generate/",
            {"grade": "CE1", "subject": "math", "count": 3},
            format="json",
        )
        assert resp.status_code == 200
        user.refresh_from_db()
        assert user.credits == 99

    def test_generate_refunds_on_failure(self, auth_client, user, monkeypatch):
        def boom(**kwargs):
            raise QuestGenerationError("boom", status_code=500)

        monkeypatch.setattr("apps.quests.views.generate_challenges", boom)
        resp = auth_client.post(
            "/api/quests/generate/",
            {"grade": "CE1", "subject": "math", "count": 3},
            format="json",
        )
        assert resp.status_code == 502
        user.refresh_from_db()
        assert user.credits == 100

    def test_generate_without_credits_returns_402(self, auth_client, user):
        user.credits = 0
        user.save(update_fields=["credits"])
        resp = auth_client.post(
            "/api/quests/generate/",
            {"grade": "CE1", "subject": "math", "count": 3},
            format="json",
        )
        assert resp.status_code == 402
        assert resp.data["code"] == "NO_CREDITS"


@pytest.mark.django_db
class TestDictationCredits:
    def _submit_handwriting(self, api_client, version):
        pin = "999001"
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]
        return api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            data={
                "challenge_id": challenges[0]["id"],
                "image": SimpleUploadedFile("a.png", b"fake", content_type="image/png"),
            },
            format="multipart",
        )

    def test_dictation_decrements_owner_credits(
        self, api_client, user, handwriting_version
    ):
        resp = self._submit_handwriting(api_client, handwriting_version)
        assert resp.status_code == 200
        user.refresh_from_db()
        assert user.credits == 99

    def test_dictation_records_vision_usage_for_owner(
        self, api_client, user, handwriting_version
    ):
        from apps.quests.models import TokenUsage

        resp = self._submit_handwriting(api_client, handwriting_version)
        assert resp.status_code == 200
        usage = TokenUsage.objects.get(capability="vision")
        assert usage.owner_id == user.id
        assert usage.total_tokens == 0

    def test_dictation_without_credits_returns_402(
        self, api_client, user, handwriting_version
    ):
        user.credits = 0
        user.save(update_fields=["credits"])
        resp = self._submit_handwriting(api_client, handwriting_version)
        assert resp.status_code == 402
        assert resp.data["code"] == "NO_CREDITS"

    def test_auto_fail_does_not_consume_credit(
        self, api_client, user, handwriting_version, monkeypatch
    ):
        from apps.quests.services.attempts import MAX_ATTEMPTS

        def wrong(*args, **kwargs):
            return {"transcribed_text": "mauvais", "confidence": 1.0}

        monkeypatch.setattr("apps.quests.services.attempts.recognize", wrong)

        pin = "999001"
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]
        url = f"/api/public/playthroughs/{playthrough_id}/attempts/"
        image = SimpleUploadedFile("a.png", b"fake", content_type="image/png")

        for _ in range(MAX_ATTEMPTS):
            resp = api_client.post(
                url,
                data={"challenge_id": challenges[0]["id"], "image": image},
                format="multipart",
            )
            assert resp.status_code == 200

        user.refresh_from_db()
        assert user.credits == 100 - MAX_ATTEMPTS

        resp = api_client.post(
            url,
            data={"challenge_id": challenges[0]["id"], "image": image},
            format="multipart",
        )
        assert resp.status_code == 200
        assert resp.data["auto_failed"] is True
        user.refresh_from_db()
        assert user.credits == 100 - MAX_ATTEMPTS
