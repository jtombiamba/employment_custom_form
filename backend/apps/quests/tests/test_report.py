import pytest
from django.utils import timezone

from apps.accounts.models import Child
from apps.quests.models import Attempt, Challenge, Playthrough, Quest, QuestVersion


@pytest.fixture
def quest_with_playthroughs(user):
    quest = Quest.objects.create(owner=user, title="Rapport", target_grade="CE1")
    version = QuestVersion.objects.create(
        quest=quest, status="published", published_at=timezone.now()
    )
    c1 = Challenge.objects.create(
        quest_version=version,
        order_index=0,
        input_type="number_pad",
        topic="soustraction",
        display_text="14 - 6 = ?",
        expected_answer="8",
        points=15,
    )
    c2 = Challenge.objects.create(
        quest_version=version,
        order_index=1,
        input_type="number_pad",
        topic="addition",
        display_text="5 + 5 = ?",
        expected_answer="10",
        points=15,
    )

    p = Playthrough.objects.create(
        quest=quest, quest_version=version, status="completed", score=15
    )
    Attempt.objects.create(
        playthrough=p, challenge=c1, is_correct=False, answered_value="9", retry_count=0
    )
    Attempt.objects.create(
        playthrough=p, challenge=c1, is_correct=True, answered_value="8", retry_count=1
    )
    Attempt.objects.create(
        playthrough=p, challenge=c2, is_correct=True, answered_value="10", retry_count=0
    )
    Attempt.objects.create(
        playthrough=p,
        challenge=c2,
        is_correct=False,
        answered_value="",
        retry_count=0,
        skipped=True,
    )

    Playthrough.objects.create(
        quest=quest, quest_version=version, status="in_progress", score=0
    )
    return quest


@pytest.mark.django_db
class TestQuestReport:
    def test_report_aggregates_topics(self, auth_client, quest_with_playthroughs):
        quest = quest_with_playthroughs
        resp = auth_client.get(f"/api/quests/{quest.id}/report/")
        assert resp.status_code == 200

        assert resp.data["completed_count"] == 1
        assert resp.data["playthrough_count"] == 2
        assert resp.data["average_score"] == 15
        assert resp.data["total_points"] == 30

        topics = {t["topic"]: t for t in resp.data["topics"]}
        assert topics["soustraction"]["attempts"] == 2
        assert topics["soustraction"]["correct"] == 1
        assert topics["soustraction"]["retries"] == 1
        assert topics["soustraction"]["accuracy"] == 0.5
        assert topics["addition"]["correct"] == 1

    def test_report_challenges_show_retries(self, auth_client, quest_with_playthroughs):
        quest = quest_with_playthroughs
        resp = auth_client.get(f"/api/quests/{quest.id}/report/")
        challenges = {c["display_text"]: c for c in resp.data["challenges"]}
        assert challenges["14 - 6 = ?"]["attempts"] == 2
        assert challenges["14 - 6 = ?"]["retries"] == 1
        assert challenges["5 + 5 = ?"]["correct"] == 1

    def test_report_counts_skipped_separately(
        self, auth_client, quest_with_playthroughs
    ):
        quest = quest_with_playthroughs
        resp = auth_client.get(f"/api/quests/{quest.id}/report/")

        topics = {t["topic"]: t for t in resp.data["topics"]}
        assert topics["addition"]["skipped"] == 1
        assert topics["addition"]["retries"] == 0
        assert topics["addition"]["accuracy"] == 1.0

        challenges = {c["display_text"]: c for c in resp.data["challenges"]}
        assert challenges["5 + 5 = ?"]["skipped"] == 1
        assert challenges["5 + 5 = ?"]["retries"] == 0

    def test_report_non_owner_forbidden(self, other_client, quest_with_playthroughs):
        resp = other_client.get(f"/api/quests/{quest_with_playthroughs.id}/report/")
        assert resp.status_code == 404

    def test_report_playthrough_includes_child_id(self, auth_client, user):
        quest = Quest.objects.create(owner=user, title="R")
        version = QuestVersion.objects.create(
            quest=quest, status="published", published_at=timezone.now()
        )
        child = Child.objects.create(parent=user, name="Léa")
        Playthrough.objects.create(
            quest=quest,
            quest_version=version,
            child=child,
            child_name="Léa",
            status="completed",
        )
        resp = auth_client.get(f"/api/quests/{quest.id}/report/")
        assert resp.status_code == 200
        assert resp.data["playthroughs"][0]["child_id"] == str(child.id)
        assert resp.data["playthroughs"][0]["child_name"] == "Léa"
