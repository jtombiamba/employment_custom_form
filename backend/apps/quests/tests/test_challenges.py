import pytest

from apps.quests.models import Challenge, ChallengeOption, Quest


@pytest.fixture
def quest(user):
    return Quest.objects.create(
        owner=user, title="Aventure CE1", target_grade="CE1", subject="math"
    )


@pytest.mark.django_db
class TestChallengeCRUD:
    def test_create_multiple_choice_challenge(self, auth_client, quest):
        resp = auth_client.post(
            f"/api/quests/{quest.id}/challenges/",
            {
                "subject": "reading",
                "topic": "compréhension",
                "input_type": "multiple_choice",
                "display_text": "Léo a pris son parapluie. Quel temps fait-il ?",
                "spoken_text": "Léo a pris son parapluie. Quel temps fait-il ?",
                "hint_text": "Pense à quand on porte un parapluie.",
                "expected_answer": "opt_b",
                "recognition_mode": "option",
                "points": 15,
                "options": [
                    {
                        "order_index": 0,
                        "label": "Soleil",
                        "value": "opt_a",
                        "icon": "☀️",
                    },
                    {"order_index": 1, "label": "Pluie", "value": "opt_b", "icon": "🌧️"},
                ],
            },
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["input_type"] == "multiple_choice"
        assert len(resp.data["options"]) == 2
        assert resp.data["expected_answer"] == "opt_b"

    def test_create_handwriting_challenge(self, auth_client, quest):
        resp = auth_client.post(
            f"/api/quests/{quest.id}/challenges/",
            {
                "subject": "math",
                "topic": "soustraction",
                "input_type": "handwriting_pad",
                "display_text": "14 - 6 = ?",
                "spoken_text": "Quatorze moins six égale quoi ?",
                "expected_answer": "8",
                "accepted_aliases": ["8", "huit"],
                "recognition_mode": "numeric_digit",
            },
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["accepted_aliases"] == ["8", "huit"]

    def test_update_challenge_replaces_options(self, auth_client, quest):
        challenge = Challenge.objects.create(
            quest=quest, order_index=0, input_type="multiple_choice"
        )
        ChallengeOption.objects.create(
            challenge=challenge, order_index=0, label="Ancien", value="a"
        )
        resp = auth_client.patch(
            f"/api/quests/{quest.id}/challenges/{challenge.id}/",
            {
                "display_text": "Nouveau",
                "options": [{"order_index": 0, "label": "Neuf", "value": "b"}],
            },
            format="json",
        )
        assert resp.status_code == 200
        challenge.refresh_from_db()
        assert challenge.display_text == "Nouveau"
        assert list(challenge.options.values_list("label", flat=True)) == ["Neuf"]

    def test_reorder_challenges(self, auth_client, quest):
        c1 = Challenge.objects.create(
            quest=quest, order_index=0, input_type="number_pad"
        )
        c2 = Challenge.objects.create(
            quest=quest, order_index=1, input_type="number_pad"
        )
        resp = auth_client.post(
            f"/api/quests/{quest.id}/challenges/reorder/",
            {"challenge_ids": [str(c2.id), str(c1.id)]},
            format="json",
        )
        assert resp.status_code == 200
        c1.refresh_from_db()
        c2.refresh_from_db()
        assert c2.order_index == 0
        assert c1.order_index == 1

    def test_cannot_modify_published_quest(self, auth_client, quest):
        quest.status = "published"
        quest.save()
        resp = auth_client.post(
            f"/api/quests/{quest.id}/challenges/",
            {"input_type": "number_pad"},
            format="json",
        )
        assert resp.status_code == 403

    def test_other_user_cannot_add_challenge(self, other_client, quest):
        resp = other_client.post(
            f"/api/quests/{quest.id}/challenges/",
            {"input_type": "number_pad"},
            format="json",
        )
        assert resp.status_code == 404
