import io

import pytest
from PIL import Image

from apps.quests.models import Challenge, Quest


@pytest.fixture
def handwriting_quest(user):
    quest = Quest.objects.create(owner=user, title="Écriture", target_grade="CP")
    Challenge.objects.create(
        quest=quest,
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
    return quest


def make_png():
    """Create a tiny white PNG in memory."""
    image = Image.new("RGB", (100, 100), "white")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer


@pytest.mark.django_db
class TestHandwritingRecognition:
    def test_handwriting_attempt_via_image(self, api_client, handwriting_quest):
        pin = handwriting_quest.share_pin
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

    def test_handwriting_attempt_requires_image(self, api_client, handwriting_quest):
        pin = handwriting_quest.share_pin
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
