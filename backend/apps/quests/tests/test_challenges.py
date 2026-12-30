import pytest
from django.test import override_settings

from apps.quests.models import Challenge, ChallengeOption, Quest, QuestVersion


@pytest.fixture
def quest(user):
    quest = Quest.objects.create(
        owner=user, title="Aventure CE1", target_grade="CE1", subject="math"
    )
    QuestVersion.objects.create(quest=quest)
    return quest


@pytest.fixture
def version(quest):
    return quest.versions.first()


def challenge_url(quest, version, challenge_id=None):
    base = f"/api/quests/{quest.id}/versions/{version.id}/challenges/"
    return f"{base}{challenge_id}/" if challenge_id else base


@pytest.mark.django_db
class TestChallengeCRUD:
    def test_create_multiple_choice_challenge(self, auth_client, quest, version):
        resp = auth_client.post(
            challenge_url(quest, version),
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

    def test_create_handwriting_challenge(self, auth_client, quest, version):
        resp = auth_client.post(
            challenge_url(quest, version),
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

    def test_create_dictee_challenge(self, auth_client, quest, version):
        resp = auth_client.post(
            challenge_url(quest, version),
            {
                "subject": "reading",
                "topic": "orthographe",
                "input_type": "dictee",
                "display_text": "la pomme",
                "spoken_text": "la pomme",
                "expected_answer": "la pomme",
                "show_letter_boxes": True,
                "recognition_mode": "word_text",
                "points": 20,
            },
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["input_type"] == "dictee"
        assert resp.data["show_letter_boxes"] is True
        assert resp.data["display_text"] == "la pomme"
        assert resp.data["spoken_text"] == "la pomme"

    def test_dictee_requires_matching_texts(self, auth_client, quest, version):
        resp = auth_client.post(
            challenge_url(quest, version),
            {
                "input_type": "dictee",
                "display_text": "la pomme",
                "spoken_text": "la poire",
            },
            format="json",
        )
        assert resp.status_code == 400

    def test_dictee_allows_empty_create_then_edit(self, auth_client, quest, version):
        resp = auth_client.post(
            challenge_url(quest, version),
            {"input_type": "dictee"},
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["display_text"] == ""
        assert resp.data["spoken_text"] == ""
        assert resp.data["recognition_mode"] == "word_text"

    def test_dictee_fills_missing_text(self, auth_client, quest, version):
        resp = auth_client.post(
            challenge_url(quest, version),
            {
                "input_type": "dictee",
                "spoken_text": "la pomme",
            },
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["display_text"] == "la pomme"
        assert resp.data["recognition_mode"] == "word_text"

    def test_spoken_text_over_255_chars_rejected(self, auth_client, quest, version):
        resp = auth_client.post(
            challenge_url(quest, version),
            {
                "input_type": "number_pad",
                "spoken_text": "a" * 256,
            },
            format="json",
        )
        assert resp.status_code == 400

    def test_hint_text_over_255_chars_rejected(self, auth_client, quest, version):
        resp = auth_client.post(
            challenge_url(quest, version),
            {
                "input_type": "number_pad",
                "hint_text": "b" * 256,
            },
            format="json",
        )
        assert resp.status_code == 400

    def test_update_challenge_replaces_options(self, auth_client, quest, version):
        challenge = Challenge.objects.create(
            quest_version=version, order_index=0, input_type="multiple_choice"
        )
        ChallengeOption.objects.create(
            challenge=challenge, order_index=0, label="Ancien", value="a"
        )
        resp = auth_client.patch(
            challenge_url(quest, version, challenge.id),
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

    def test_reorder_challenges(self, auth_client, quest, version):
        c1 = Challenge.objects.create(
            quest_version=version, order_index=0, input_type="number_pad"
        )
        c2 = Challenge.objects.create(
            quest_version=version, order_index=1, input_type="number_pad"
        )
        resp = auth_client.post(
            f"/api/quests/{quest.id}/versions/{version.id}/challenges/reorder/",
            {"challenge_ids": [str(c2.id), str(c1.id)]},
            format="json",
        )
        assert resp.status_code == 200
        c1.refresh_from_db()
        c2.refresh_from_db()
        assert c2.order_index == 0
        assert c1.order_index == 1

    def test_cannot_modify_published_version(self, auth_client, quest, version):
        version.status = "published"
        version.save()
        quest.status = "published"
        quest.save()
        resp = auth_client.post(
            challenge_url(quest, version),
            {"input_type": "number_pad"},
            format="json",
        )
        assert resp.status_code == 403

    def test_other_user_cannot_add_challenge(self, other_client, quest, version):
        resp = other_client.post(
            challenge_url(quest, version),
            {"input_type": "number_pad"},
            format="json",
        )
        assert resp.status_code == 404

    @override_settings(QUESTS_MAX_CHALLENGES=2)
    def test_create_rejected_when_limit_reached(self, auth_client, quest, version):
        for _ in range(2):
            resp = auth_client.post(
                challenge_url(quest, version),
                {"input_type": "number_pad"},
                format="json",
            )
            assert resp.status_code == 201

        resp = auth_client.post(
            challenge_url(quest, version),
            {"input_type": "number_pad"},
            format="json",
        )
        assert resp.status_code == 400
        assert "Nombre maximum de défis" in str(resp.data)
