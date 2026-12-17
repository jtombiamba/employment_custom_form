import io

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.utils import timezone
from PIL import Image

from apps.quests.models import Challenge, Playthrough, Quest, QuestVersion


@pytest.fixture
def handwriting_version(user):
    quest = Quest.objects.create(owner=user, title="Écriture", target_grade="CP")
    version = QuestVersion.objects.create(
        quest=quest,
        status="published",
        published_at=timezone.now(),
        share_pin="654321",
    )
    Challenge.objects.create(
        quest_version=version,
        order_index=0,
        input_type="handwriting_pad",
        subject="reading",
        topic="orthographe",
        display_text="Écris le mot « chat »",
        expected_answer="chat",
        accepted_aliases=["le chat"],
        recognition_mode="word_text",
        points=15,
    )
    return version


@pytest.fixture
def dictee_version(user):
    quest = Quest.objects.create(owner=user, title="Dictée", target_grade="CP")
    version = QuestVersion.objects.create(
        quest=quest,
        status="published",
        published_at=timezone.now(),
        share_pin="112233",
    )
    Challenge.objects.create(
        quest_version=version,
        order_index=0,
        input_type="dictee",
        subject="reading",
        topic="orthographe",
        display_text="la pomme",
        spoken_text="la pomme",
        expected_answer="la pomme",
        show_letter_boxes=True,
        recognition_mode="word_text",
        points=20,
    )
    return version


@pytest.fixture
def number_version(user):
    quest = Quest.objects.create(owner=user, title="Calcul", target_grade="CP")
    version = QuestVersion.objects.create(
        quest=quest,
        status="published",
        published_at=timezone.now(),
        share_pin="445566",
    )
    Challenge.objects.create(
        quest_version=version,
        order_index=0,
        input_type="number_pad",
        subject="math",
        topic="addition",
        display_text="14 - 6 = ?",
        expected_answer="8",
        recognition_mode="numeric_digit",
        points=15,
    )
    return version


def make_png():
    """Create a tiny white PNG in memory."""
    image = Image.new("RGB", (100, 100), "white")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer


@pytest.mark.django_db
class TestHandwritingRecognition:
    def test_handwriting_attempt_via_image(self, api_client, handwriting_version):
        pin = handwriting_version.share_pin
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]

        resp = api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            data={"challenge_id": challenges[0]["id"], "image": make_png()},
            format="multipart",
        )
        assert resp.status_code == 200
        assert resp.data["is_correct"] is True
        assert resp.data["transcribed_text"] == "chat"

    def test_dictee_attempt_via_image(self, api_client, dictee_version):
        pin = dictee_version.share_pin
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        assert challenges[0]["input_type"] == "dictee"
        assert challenges[0]["show_letter_boxes"] is True
        assert challenges[0]["display_text"] == "la pomme"
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]

        resp = api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            data={"challenge_id": challenges[0]["id"], "image": make_png()},
            format="multipart",
        )
        assert resp.status_code == 200
        assert resp.data["is_correct"] is True
        assert resp.data["transcribed_text"] == "la pomme"

    def test_handwriting_attempt_requires_image(self, api_client, handwriting_version):
        pin = handwriting_version.share_pin
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]

        resp = api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            data={"challenge_id": challenges[0]["id"]},
            format="json",
        )
        assert resp.status_code == 400

    def test_handwriting_unavailable_returns_503(
        self, api_client, handwriting_version, monkeypatch
    ):
        from apps.quests.services.providers.base import VisionUnavailable

        pin = handwriting_version.share_pin
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]

        def unavailable(*args, **kwargs):
            raise VisionUnavailable("Service d'IA indisponible")

        monkeypatch.setattr("apps.quests.services.attempts.recognize", unavailable)

        resp = api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            data={"challenge_id": challenges[0]["id"], "image": make_png()},
            format="multipart",
        )
        assert resp.status_code == 503
        assert resp.data["code"] == "AI_UNAVAILABLE"

    def test_handwriting_requires_image_error_code(
        self, api_client, handwriting_version
    ):
        pin = handwriting_version.share_pin
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]

        resp = api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            data={"challenge_id": challenges[0]["id"]},
            format="json",
        )
        assert resp.status_code == 400
        assert resp.data["code"] == "IMAGE_REQUIRED"

    def test_image_too_large_returns_413(self, api_client, handwriting_version):
        pin = handwriting_version.share_pin
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]

        big = SimpleUploadedFile(
            "big.png", b"\x00" * (2 * 1024 * 1024 + 1), content_type="image/png"
        )
        resp = api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            data={"challenge_id": challenges[0]["id"], "image": big},
            format="multipart",
        )
        assert resp.status_code == 413
        assert resp.data["code"] == "IMAGE_TOO_LARGE"


@pytest.mark.django_db
class TestDictationAttemptLimit:
    def test_auto_fails_after_five_attempts(
        self, api_client, dictee_version, monkeypatch
    ):
        from apps.quests.services.attempts import MAX_ATTEMPTS

        def wrong(*args, **kwargs):
            return {"transcribed_text": "mauvais", "confidence": 1.0}

        monkeypatch.setattr("apps.quests.services.attempts.recognize", wrong)

        pin = dictee_version.share_pin
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]
        url = f"/api/public/playthroughs/{playthrough_id}/attempts/"

        for _ in range(MAX_ATTEMPTS):
            resp = api_client.post(
                url,
                data={"challenge_id": challenges[0]["id"], "image": make_png()},
                format="multipart",
            )
            assert resp.status_code == 200
            assert resp.data["is_correct"] is False

        resp = api_client.post(
            url,
            data={"challenge_id": challenges[0]["id"], "image": make_png()},
            format="multipart",
        )
        assert resp.status_code == 200
        assert resp.data["auto_failed"] is True
        assert resp.data["correct_answer"] == "la pomme"
        assert resp.data["points_awarded"] == 0

        playthrough = Playthrough.objects.get(id=playthrough_id)
        assert playthrough.attempts.count() == MAX_ATTEMPTS

    def test_limit_does_not_apply_to_other_input_types(
        self, api_client, number_version
    ):
        pin = number_version.share_pin
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]
        url = f"/api/public/playthroughs/{playthrough_id}/attempts/"

        for _ in range(10):
            resp = api_client.post(
                url,
                data={"challenge_id": challenges[0]["id"], "answer": "99"},
                format="json",
            )
            assert resp.status_code == 200
            assert resp.data.get("auto_failed") is None


@pytest.mark.django_db
class TestHandwritingImageStorage:
    def test_image_not_stored_by_default(self, api_client, handwriting_version):
        pin = handwriting_version.share_pin
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]

        api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            data={"challenge_id": challenges[0]["id"], "image": make_png()},
            format="multipart",
        )

        playthrough = Playthrough.objects.get(id=playthrough_id)
        assert playthrough.attempts.get().image_key == ""

    @override_settings(STORE_HANDWRITING_IMAGES=True)
    def test_image_stored_when_enabled(self, api_client, handwriting_version):
        pin = handwriting_version.share_pin
        challenges = api_client.get(f"/api/public/quests/{pin}/").data["challenges"]
        playthrough_id = api_client.post(
            f"/api/public/quests/{pin}/playthroughs/", format="json"
        ).data["playthrough_id"]

        api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            data={"challenge_id": challenges[0]["id"], "image": make_png()},
            format="multipart",
        )

        playthrough = Playthrough.objects.get(id=playthrough_id)
        image_key = playthrough.attempts.get().image_key
        assert image_key.startswith("handwriting/")
        assert image_key.endswith(".png")
