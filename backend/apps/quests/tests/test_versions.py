import pytest

from apps.accounts.models import Child
from apps.quests.models import Challenge, Quest, QuestShareLink, QuestVersion


@pytest.fixture
def quest(user):
    return Quest.objects.create(owner=user, title="Versionné", target_grade="CE1")


@pytest.fixture
def child(user):
    return Child.objects.create(parent=user, name="Léa")


def make_challenge(version, display_text="1 + 1 = ?", expected_answer="2"):
    return Challenge.objects.create(
        quest_version=version,
        order_index=0,
        input_type="number_pad",
        display_text=display_text,
        expected_answer=expected_answer,
    )


def publish(auth_client, version, child):
    return auth_client.post(
        f"/api/quests/{version.quest_id}/versions/{version.id}/publish/",
        {"child_ids": [str(child.id)]},
        format="json",
    )


def publish_pin(auth_client, version, child):
    resp = publish(auth_client, version, child)
    assert resp.status_code == 200
    return resp.data["share_links"][0]["pin"]


def create_new(auth_client, quest):
    return auth_client.post(f"/api/quests/{quest.id}/versions/new/")


@pytest.mark.django_db
class TestQuestVersions:
    def test_new_version_copies_published_challenges(self, auth_client, quest, child):
        v1 = QuestVersion.objects.create(quest=quest)
        make_challenge(v1, "1 + 1 = ?")
        assert publish(auth_client, v1, child).status_code == 200

        resp = create_new(auth_client, quest)
        assert resp.status_code == 201

        v2 = QuestVersion.objects.get(id=resp.data["id"])
        assert v2.status == "draft"
        assert v2.version_number == 2
        assert v2.challenges.count() == 1
        copied = v2.challenges.first()
        assert copied.display_text == "1 + 1 = ?"
        assert copied.audio_url == ""
        assert copied.hint_audio_url == ""

    def test_new_version_increments_number(self, auth_client, quest):
        first = QuestVersion.objects.create(quest=quest)
        first.refresh_from_db()
        assert first.version_number == 1

        resp = create_new(auth_client, quest)
        assert resp.status_code == 201
        assert QuestVersion.objects.get(id=resp.data["id"]).version_number == 2

    def test_first_version_auto_created_on_quest_create(self, auth_client):
        resp = auth_client.post(
            "/api/quests/",
            {"title": "Avec version", "target_grade": "CP", "subject": "math"},
            format="json",
        )
        assert resp.status_code == 201
        quest = Quest.objects.get(id=resp.data["id"])
        assert quest.versions.count() == 1
        assert quest.versions.first().version_number == 1

    def test_list_versions(self, auth_client, quest):
        QuestVersion.objects.create(quest=quest)
        resp = auth_client.get(f"/api/quests/{quest.id}/versions/")
        assert resp.status_code == 200
        assert len(resp.data) == 1

    def test_non_owner_cannot_create_version(self, other_client, quest):
        resp = other_client.post(f"/api/quests/{quest.id}/versions/new/")
        assert resp.status_code == 404


@pytest.mark.django_db
class TestPublishLifecycle:
    def test_republish_archives_old_and_issues_new_pin(
        self, auth_client, api_client, quest, child
    ):
        v1 = QuestVersion.objects.create(quest=quest)
        make_challenge(v1)
        pin1 = publish_pin(auth_client, v1, child)
        v1.refresh_from_db()

        resp = create_new(auth_client, quest)
        v2 = QuestVersion.objects.get(id=resp.data["id"])
        pin2 = publish_pin(auth_client, v2, child)

        v1.refresh_from_db()
        v2.refresh_from_db()
        assert v1.status == "archived"
        assert v2.status == "published"
        assert pin2 != pin1

        assert api_client.get(f"/api/public/quests/{pin1}/").status_code == 404
        assert api_client.get(f"/api/public/quests/{pin2}/").status_code == 200

    def test_only_one_published_version(self, auth_client, quest, child):
        v1 = QuestVersion.objects.create(quest=quest)
        make_challenge(v1)
        publish(auth_client, v1, child)

        v2 = QuestVersion.objects.create(quest=quest)
        make_challenge(v2, "2 + 2 = ?")
        publish(auth_client, v2, child)

        assert QuestVersion.objects.filter(quest=quest, status="published").count() == 1

    def test_draft_version_not_served(self, api_client, quest, child):
        version = QuestVersion.objects.create(quest=quest)
        QuestShareLink.objects.create(quest_version=version, child=child, pin="111111")
        assert api_client.get("/api/public/quests/111111/").status_code == 404

    def test_playthrough_keeps_original_version(
        self, auth_client, api_client, quest, child
    ):
        v1 = QuestVersion.objects.create(quest=quest)
        make_challenge(v1, "3 + 3 = ?", expected_answer="6")
        pin1 = publish_pin(auth_client, v1, child)
        v1.refresh_from_db()

        start = api_client.post(
            f"/api/public/quests/{pin1}/playthroughs/", format="json"
        )
        playthrough_id = start.data["playthrough_id"]

        resp = create_new(auth_client, quest)
        v2 = QuestVersion.objects.get(id=resp.data["id"])
        make_challenge(v2, "9 + 9 = ?")
        publish(auth_client, v2, child)

        c1 = v1.challenges.first()
        attempt = api_client.post(
            f"/api/public/playthroughs/{playthrough_id}/attempts/",
            {"challenge_id": str(c1.id), "answer": "6"},
            format="json",
        )
        assert attempt.status_code == 200
        assert attempt.data["is_correct"] is True
