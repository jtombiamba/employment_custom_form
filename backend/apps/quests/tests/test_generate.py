import pytest
from django.test import override_settings

from apps.quests.services.providers.base import QuestGenerationError


@pytest.mark.django_db
class TestQuestGenerate:
    def test_generate_math_challenges(self, auth_client):
        resp = auth_client.post(
            "/api/quests/generate/",
            {"grade": "CE1", "subject": "math", "count": 3},
            format="json",
        )
        assert resp.status_code == 200
        challenges = resp.data["challenges"]
        assert len(challenges) == 3
        for challenge in challenges:
            assert challenge["subject"] == "math"
            assert challenge["input_type"] == "number_pad"
            assert challenge["display_text"]
            assert challenge["expected_answer"]

    def test_generate_reading_challenges_have_options(self, auth_client):
        resp = auth_client.post(
            "/api/quests/generate/",
            {"grade": "CP", "subject": "reading", "count": 2},
            format="json",
        )
        assert resp.status_code == 200
        challenges = resp.data["challenges"]
        assert len(challenges) == 2
        for challenge in challenges:
            assert challenge["input_type"] == "multiple_choice"
            assert len(challenge["options"]) == 3
            assert challenge["recognition_mode"] == "option"

    @override_settings(QUESTS_MAX_CHALLENGES=20)
    def test_generate_respects_configured_count_limit(self, auth_client):
        resp = auth_client.post(
            "/api/quests/generate/",
            {"grade": "CP", "subject": "mixed", "count": 20},
            format="json",
        )
        assert resp.status_code == 200
        assert len(resp.data["challenges"]) == 20

    @override_settings(QUESTS_MAX_CHALLENGES=20)
    def test_generate_rejects_count_above_limit(self, auth_client):
        resp = auth_client.post(
            "/api/quests/generate/",
            {"grade": "CP", "subject": "mixed", "count": 21},
            format="json",
        )
        assert resp.status_code == 400

    def test_generate_rejects_invalid_count(self, auth_client):
        resp = auth_client.post(
            "/api/quests/generate/",
            {"grade": "CP", "subject": "math", "count": 99},
            format="json",
        )
        assert resp.status_code == 400

    def test_generate_requires_auth(self, api_client):
        assert (
            api_client.post(
                "/api/quests/generate/",
                {"grade": "CP", "subject": "math", "count": 2},
                format="json",
            ).status_code
            == 401
        )

    def test_generate_ai_failure_returns_502(self, auth_client, monkeypatch):
        def boom(**kwargs):
            raise QuestGenerationError(
                "Gemini API error: model not found", status_code=404
            )

        monkeypatch.setattr("apps.quests.views.generate_challenges", boom)
        resp = auth_client.post(
            "/api/quests/generate/",
            {"grade": "CP", "subject": "math", "count": 3},
            format="json",
        )
        assert resp.status_code == 502
        assert resp.data["detail"]
