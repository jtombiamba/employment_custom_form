import pytest

from apps.quests.models import Quest


@pytest.mark.django_db
class TestQuestCRUD:
    def test_create_quest(self, auth_client):
        resp = auth_client.post(
            "/api/quests/",
            {
                "title": "Aventure de maths CE1",
                "description": "Additions et soustractions",
                "target_grade": "CE1",
                "subject": "math",
                "theme": "sunburst_jump_rope",
                "settings": {"allow_hints": True},
            },
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["title"] == "Aventure de maths CE1"
        assert resp.data["target_grade"] == "CE1"
        assert resp.data["status"] == "draft"
        assert resp.data["owner_id"] is not None

    def test_create_quest_cm2_grade(self, auth_client):
        resp = auth_client.post(
            "/api/quests/",
            {"title": "Maths CM2", "target_grade": "CM2"},
            format="json",
        )
        assert resp.status_code == 201
        assert resp.data["target_grade"] == "CM2"

    def test_list_quests_returns_own_only(self, auth_client, user, other_user):
        Quest.objects.create(owner=user, title="Ma quête")
        Quest.objects.create(owner=other_user, title="Quête de l'autre")

        resp = auth_client.get("/api/quests/")
        assert resp.status_code == 200
        assert [q["title"] for q in resp.data["results"]] == ["Ma quête"]
        assert resp.data["count"] == 1

    def test_list_quests_paginates(self, auth_client, user):
        for index in range(12):
            Quest.objects.create(owner=user, title=f"Quête {index}")

        resp = auth_client.get("/api/quests/")
        assert resp.status_code == 200
        assert resp.data["count"] == 12
        assert len(resp.data["results"]) == 10
        assert resp.data["next"] is not None
        assert resp.data["previous"] is None

        page2 = auth_client.get("/api/quests/", {"page": 2})
        assert page2.status_code == 200
        assert len(page2.data["results"]) == 2
        assert page2.data["next"] is None
        assert page2.data["previous"] is not None

    def test_retrieve_quest(self, auth_client, user):
        quest = Quest.objects.create(owner=user, title="Lecture CP")
        resp = auth_client.get(f"/api/quests/{quest.id}/")
        assert resp.status_code == 200
        assert resp.data["title"] == "Lecture CP"

    def test_other_user_cannot_access(self, other_client, user):
        quest = Quest.objects.create(owner=user, title="Privée")
        resp = other_client.get(f"/api/quests/{quest.id}/")
        assert resp.status_code == 404

    def test_update_quest(self, auth_client, user):
        quest = Quest.objects.create(owner=user, title="Avant")
        resp = auth_client.patch(
            f"/api/quests/{quest.id}/", {"title": "Après"}, format="json"
        )
        assert resp.status_code == 200
        quest.refresh_from_db()
        assert quest.title == "Après"

    def test_archive_quest_is_soft_delete(self, auth_client, user):
        quest = Quest.objects.create(owner=user, title="À archiver")
        resp = auth_client.delete(f"/api/quests/{quest.id}/")
        assert resp.status_code == 204
        quest.refresh_from_db()
        assert quest.is_archived is True
        assert Quest.objects.filter(owner=user, is_archived=False).count() == 0

    def test_unauthenticated_rejected(self, api_client):
        assert api_client.get("/api/quests/").status_code == 401
