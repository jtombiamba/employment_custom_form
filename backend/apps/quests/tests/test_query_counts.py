import pytest
from django.urls import reverse

from apps.quests.models import Challenge, ChallengeOption, Quest, QuestVersion

pytestmark = pytest.mark.django_db


def _make_quest(user, title="Quête"):
    quest = Quest.objects.create(owner=user, title=title, target_grade="CE1")
    version = QuestVersion.objects.create(quest=quest)
    c1 = Challenge.objects.create(
        quest_version=version,
        order_index=0,
        input_type="multiple_choice",
        display_text="1 + 1 = ?",
        expected_answer="2",
    )
    c2 = Challenge.objects.create(
        quest_version=version,
        order_index=1,
        input_type="multiple_choice",
        display_text="2 + 2 = ?",
        expected_answer="4",
    )
    ChallengeOption.objects.create(challenge=c1, order_index=0, label="2", value="2")
    ChallengeOption.objects.create(challenge=c2, order_index=0, label="4", value="4")
    return quest


class TestQuestListQueryCount:
    def test_list_quests_constant_queries(
        self, auth_client, user, django_assert_num_queries
    ):
        for i in range(5):
            _make_quest(user, f"Quête {i}")

        with django_assert_num_queries(5):
            resp = auth_client.get(reverse("quest-list-create"))

        assert resp.status_code == 200
        assert resp.data["count"] == 5
        assert len(resp.data["results"]) == 5


class TestQuestDetailQueryCount:
    def test_retrieve_quest_constant_queries(
        self, auth_client, user, django_assert_num_queries
    ):
        quest = _make_quest(user)

        with django_assert_num_queries(4):
            resp = auth_client.get(reverse("quest-detail", args=[quest.id]))

        assert resp.status_code == 200
        assert resp.data["versions_count"] == 1
        assert len(resp.data["latest_version"]["challenges"]) == 2


class TestQuestVersionListQueryCount:
    def test_list_versions_constant_queries(
        self, auth_client, user, django_assert_num_queries
    ):
        quest = Quest.objects.create(owner=user, title="Q")
        for _ in range(3):
            version = QuestVersion.objects.create(quest=quest)
            challenge = Challenge.objects.create(
                quest_version=version,
                order_index=0,
                input_type="multiple_choice",
                display_text="x",
                expected_answer="1",
            )
            ChallengeOption.objects.create(
                challenge=challenge, order_index=0, label="1", value="1"
            )

        with django_assert_num_queries(3):
            resp = auth_client.get(reverse("quest-version-list", args=[quest.id]))

        assert resp.status_code == 200
        assert len(resp.data) == 3


class TestQuestVersionDetailQueryCount:
    def test_retrieve_version_constant_queries(
        self, auth_client, user, django_assert_num_queries
    ):
        quest = Quest.objects.create(owner=user, title="Q")
        version = QuestVersion.objects.create(quest=quest)
        for i in range(3):
            challenge = Challenge.objects.create(
                quest_version=version,
                order_index=i,
                input_type="multiple_choice",
                display_text=f"x{i}",
                expected_answer="1",
            )
            ChallengeOption.objects.create(
                challenge=challenge, order_index=0, label="1", value="1"
            )

        with django_assert_num_queries(3):
            resp = auth_client.get(
                reverse("quest-version-detail", args=[quest.id, version.id])
            )

        assert resp.status_code == 200
        assert len(resp.data["challenges"]) == 3
