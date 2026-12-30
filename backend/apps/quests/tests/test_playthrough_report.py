import pytest
from django.utils import timezone

from apps.quests.models import Attempt, Challenge, Playthrough, Quest, QuestVersion
from apps.quests.services.report import build_playthrough_report


@pytest.fixture
def quest_with_completed_playthrough(user):
    quest = Quest.objects.create(owner=user, title="Notes", target_grade="CE1")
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

    playthrough = Playthrough.objects.create(
        quest=quest,
        quest_version=version,
        child_name="Léa",
        status="completed",
        score=15,
        completed_at=timezone.now(),
    )
    Attempt.objects.create(
        playthrough=playthrough,
        challenge=c1,
        is_correct=False,
        answered_value="9",
        retry_count=0,
    )
    Attempt.objects.create(
        playthrough=playthrough,
        challenge=c1,
        is_correct=True,
        answered_value="8",
        retry_count=1,
        points_awarded=15,
    )
    Attempt.objects.create(
        playthrough=playthrough,
        challenge=c2,
        is_correct=False,
        answered_value="",
        retry_count=0,
        skipped=True,
    )
    return quest, playthrough


@pytest.mark.django_db
class TestPlaythroughReportService:
    def test_build_playthrough_report_keeps_attempt_history(
        self, quest_with_completed_playthrough
    ):
        _, playthrough = quest_with_completed_playthrough
        challenges = list(
            playthrough.quest_version.challenges.all().order_by("order_index")
        )
        attempts = list(playthrough.attempts.all().order_by("created_at", "id"))

        report = build_playthrough_report(playthrough, challenges, attempts)

        assert report["playthrough"]["child_name"] == "Léa"
        assert report["playthrough"]["status"] == "completed"
        assert report["attempts_count"] == 3
        assert report["total_points"] == 30
        assert report["points_earned"] == 15

        by_display = {c["display_text"]: c for c in report["challenges"]}
        subtraction = by_display["14 - 6 = ?"]
        assert subtraction["attempts"] == 2
        assert subtraction["answers"] == ["9", "8"]
        assert subtraction["correct"] is True
        assert subtraction["retries"] == 1
        assert subtraction["skipped"] is False
        assert subtraction["points_awarded"] == 15

        addition = by_display["5 + 5 = ?"]
        assert addition["attempts"] == 1
        assert addition["answers"] == []
        assert addition["correct"] is False
        assert addition["skipped"] is True

        topics = {t["topic"]: t for t in report["topics"]}
        assert topics["soustraction"]["attempts"] == 2
        assert topics["soustraction"]["correct"] == 1
        assert topics["soustraction"]["retries"] == 1
        assert topics["soustraction"]["accuracy"] == 0.5
        assert topics["addition"]["skipped"] == 1


@pytest.mark.django_db
class TestPlaythroughReportView:
    def test_playthrough_report_returns_notes(
        self, auth_client, quest_with_completed_playthrough
    ):
        quest, playthrough = quest_with_completed_playthrough
        resp = auth_client.get(
            f"/api/quests/{quest.id}/playthroughs/{playthrough.id}/report/"
        )
        assert resp.status_code == 200
        assert resp.data["playthrough"]["child_name"] == "Léa"
        assert resp.data["attempts_count"] == 3
        assert len(resp.data["challenges"]) == 2

    def test_playthrough_report_non_owner_forbidden(
        self, other_client, quest_with_completed_playthrough
    ):
        quest, playthrough = quest_with_completed_playthrough
        resp = other_client.get(
            f"/api/quests/{quest.id}/playthroughs/{playthrough.id}/report/"
        )
        assert resp.status_code == 404

    def test_playthrough_report_missing_playthrough_404(
        self, auth_client, quest_with_completed_playthrough
    ):
        quest, _ = quest_with_completed_playthrough
        resp = auth_client.get(
            f"/api/quests/{quest.id}/playthroughs/00000000-0000-0000-0000-000000000000/report/"
        )
        assert resp.status_code == 404


@pytest.mark.django_db
class TestQuestReportIncludesPlaythroughs:
    def test_report_lists_recipients(
        self, auth_client, quest_with_completed_playthrough
    ):
        quest, playthrough = quest_with_completed_playthrough
        resp = auth_client.get(f"/api/quests/{quest.id}/report/")
        assert resp.status_code == 200

        playthroughs = resp.data["playthroughs"]
        assert len(playthroughs) == 1
        assert playthroughs[0]["id"] == str(playthrough.id)
        assert playthroughs[0]["child_name"] == "Léa"
        assert playthroughs[0]["status"] == "completed"
        assert playthroughs[0]["score"] == 15
