import pytest

from apps.accounts.services.credits import credit_cost_for_tokens
from apps.quests.models import TokenUsage
from apps.quests.services.usage_summary import build_usage_summary

pytestmark = pytest.mark.django_db


def _usage(user, capability, total_tokens, **kwargs):
    return TokenUsage.objects.create(
        owner=user,
        capability=capability,
        provider="mock",
        total_tokens=total_tokens,
        **kwargs,
    )


class TestBuildUsageSummary:
    def test_aggregates_per_capability_and_credits(self, user):
        _usage(user, "text", 1200)
        _usage(user, "text", 1)
        _usage(user, "vision", 0)
        _usage(user, "tts", 250)

        summary = build_usage_summary(user.id)

        assert summary["credits_spent"] == (
            credit_cost_for_tokens(1200)
            + credit_cost_for_tokens(1)
            + credit_cost_for_tokens(0)
            + credit_cost_for_tokens(250)
        )
        assert summary["totals"]["text"] == {
            "calls": 2,
            "total_tokens": 1201,
            "credits": credit_cost_for_tokens(1200) + credit_cost_for_tokens(1),
        }
        assert summary["totals"]["vision"] == {
            "calls": 1,
            "total_tokens": 0,
            "credits": 1,
        }

    def test_recent_is_newest_first_and_limited(self, user):
        for i in range(25):
            _usage(user, "text", i + 1)

        summary = build_usage_summary(user.id)

        assert len(summary["recent"]) == 20
        assert summary["recent"][0]["total_tokens"] == 25
        assert summary["recent"][-1]["total_tokens"] == 6

    def test_only_includes_owner_rows(self, user, other_user):
        _usage(user, "text", 100)
        _usage(other_user, "text", 999)

        summary = build_usage_summary(user.id)

        assert summary["totals"]["text"]["total_tokens"] == 100
        assert summary["credits_spent"] == credit_cost_for_tokens(100)


class TestUsageSummaryView:
    def test_returns_summary_for_caller(self, auth_client, user):
        _usage(user, "text", 1200)

        resp = auth_client.get("/api/quests/usage/")

        assert resp.status_code == 200
        assert resp.data["credits_spent"] == credit_cost_for_tokens(1200)
        assert resp.data["totals"]["text"]["total_tokens"] == 1200
        assert len(resp.data["recent"]) == 1
        assert resp.data["recent"][0]["capability"] == "text"

    def test_scopes_to_caller(self, auth_client, user, other_user):
        _usage(user, "text", 100)
        _usage(other_user, "text", 999)

        resp = auth_client.get("/api/quests/usage/")

        assert resp.data["totals"]["text"]["total_tokens"] == 100

    def test_requires_auth(self, api_client):
        assert api_client.get("/api/quests/usage/").status_code == 401
