"""Tests for API-span attribute enrichment on the hot-path views."""

import pytest
from django.utils import timezone

from apps.accounts.models import Child
from apps.quests.models import Challenge, Quest, QuestShareLink, QuestVersion


@pytest.mark.django_db
def test_generate_view_enriches_span(auth_client, monkeypatch):
    recorded = {}

    def fake(key, value):
        recorded[key] = value

    monkeypatch.setattr("apps.quests.views.set_span_attribute", fake)

    resp = auth_client.post(
        "/api/quests/generate/",
        {"grade": "CE1", "subject": "math", "count": 3},
        format="json",
    )

    assert resp.status_code == 200
    assert recorded["api.endpoint"] == "quest.generate"
    assert recorded["api.grade"] == "CE1"
    assert recorded["api.subject"] == "math"
    assert recorded["api.count"] == 3


@pytest.mark.django_db
def test_attempt_view_enriches_span(api_client, monkeypatch, user):
    quest = Quest.objects.create(owner=user, title="A", target_grade="CE1")
    version = QuestVersion.objects.create(
        quest=quest, status="published", published_at=timezone.now()
    )
    challenge = Challenge.objects.create(
        quest_version=version,
        order_index=0,
        input_type="number_pad",
        display_text="1 + 1 = ?",
        expected_answer="2",
        recognition_mode="numeric_digit",
        points=10,
    )
    child = Child.objects.create(parent=user, name="Léo")
    QuestShareLink.objects.create(quest_version=version, child=child, pin="123456")

    playthrough_id = api_client.post(
        "/api/public/quests/123456/playthroughs/", format="json"
    ).data["playthrough_id"]

    recorded = {}

    def fake(key, value):
        recorded[key] = value

    monkeypatch.setattr("apps.quests.public_views.set_span_attribute", fake)

    resp = api_client.post(
        f"/api/public/playthroughs/{playthrough_id}/attempts/",
        {"challenge_id": str(challenge.id), "answer": "2"},
        format="json",
    )

    assert resp.status_code == 200
    assert recorded["api.endpoint"] == "attempt.submit"
    assert recorded["api.playthrough_id"] == playthrough_id
    assert recorded["api.challenge_id"] == str(challenge.id)
    assert recorded["api.input_type"] == "number_pad"
