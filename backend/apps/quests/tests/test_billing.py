import pytest

from apps.accounts.services.credits import (
    InsufficientCreditsError,
    credit_cost_for_tokens,
)
from apps.jobs import service
from apps.quests.models import Challenge, Quest, QuestVersion, TokenUsage
from apps.quests.services.billing import bill_tts_usage
from apps.quests.services.usage import GenerationResult, Usage, tts_usage


@pytest.fixture
def tts_challenge(user):
    quest = Quest.objects.create(owner=user, title="Q", target_grade="CE1")
    version = QuestVersion.objects.create(quest=quest)
    return Challenge.objects.create(
        quest_version=version,
        order_index=0,
        input_type="number_pad",
        display_text="8 + 5 = ?",
        spoken_text="Huit plus cinq",
        hint_text="Compte sur tes doigts",
        expected_answer="13",
    )


@pytest.mark.django_db
class TestBillTtsUsage:
    def test_bill_records_and_charges_once(self, user, tts_challenge):
        usage = Usage(prompt_tokens=7, estimated_chars=28)
        cost = bill_tts_usage(
            challenge=tts_challenge, owner_id=user.id, provider="gemini", usage=usage
        )
        assert cost == 1
        user.refresh_from_db()
        assert user.credits == 99
        usage_row = TokenUsage.objects.get(challenge=tts_challenge, capability="tts")
        assert usage_row.owner_id == user.id
        assert (
            TokenUsage.objects.filter(challenge=tts_challenge, capability="tts").count()
            == 1
        )

    def test_bill_is_idempotent(self, user, tts_challenge):
        usage = Usage(prompt_tokens=7, estimated_chars=28)
        bill_tts_usage(
            challenge=tts_challenge, owner_id=user.id, provider="gemini", usage=usage
        )
        cost = bill_tts_usage(
            challenge=tts_challenge, owner_id=user.id, provider="gemini", usage=usage
        )
        assert cost == 0
        user.refresh_from_db()
        assert user.credits == 99
        assert TokenUsage.objects.filter(challenge=tts_challenge).count() == 1

    def test_bill_charges_multiple_credits_for_large_usage(self, user, tts_challenge):
        usage = Usage(prompt_tokens=1200, estimated_chars=4800)
        cost = bill_tts_usage(
            challenge=tts_challenge, owner_id=user.id, provider="gemini", usage=usage
        )
        assert cost == credit_cost_for_tokens(1200)
        user.refresh_from_db()
        assert user.credits == 100 - cost

    def test_bill_insufficient_credits_rolls_back_usage(self, user, tts_challenge):
        user.credits = 0
        user.save(update_fields=["credits"])
        usage = Usage(prompt_tokens=7, estimated_chars=28)
        with pytest.raises(InsufficientCreditsError):
            bill_tts_usage(
                challenge=tts_challenge,
                owner_id=user.id,
                provider="gemini",
                usage=usage,
            )
        assert TokenUsage.objects.filter(challenge=tts_challenge).count() == 0


@pytest.mark.django_db
class TestTtsJobBilling:
    def test_tts_job_bills_and_records_usage(self, user, tts_challenge, monkeypatch):
        from apps.quests import tasks

        monkeypatch.setattr(
            tasks, "synthesize", lambda text: (b"fake-mp3", tts_usage(text))
        )
        tasks.generate_challenge_audio(str(tts_challenge.id))

        expected_tokens = (
            tts_usage("Huit plus cinq").total_tokens
            + tts_usage("Compte sur tes doigts").total_tokens
        )
        user.refresh_from_db()
        assert user.credits == 100 - credit_cost_for_tokens(expected_tokens)
        usage = TokenUsage.objects.get(challenge=tts_challenge, capability="tts")
        assert usage.total_tokens == expected_tokens

    def test_tts_job_retry_does_not_double_charge(
        self, user, tts_challenge, monkeypatch
    ):
        from apps.quests import tasks

        monkeypatch.setattr(
            tasks, "synthesize", lambda text: (b"fake-mp3", tts_usage(text))
        )
        job = service.enqueue(
            "quests.generate_challenge_audio", {"challenge_id": str(tts_challenge.id)}
        )
        service.run_job(job.id)
        service.run_job(job.id)

        user.refresh_from_db()
        assert user.credits == 99
        assert TokenUsage.objects.filter(challenge=tts_challenge).count() == 1


@pytest.mark.django_db
class TestGenerateTokenBilling:
    def test_generate_charges_based_on_tokens(self, auth_client, user, monkeypatch):
        from apps.quests import views

        fake = lambda **kwargs: GenerationResult(
            challenges=[{"subject": "math"}],
            usage=Usage(prompt_tokens=100, completion_tokens=1100),
            provider="mock",
        )
        monkeypatch.setattr(views, "generate_challenges", fake)

        resp = auth_client.post(
            "/api/quests/generate/",
            {"grade": "CE1", "subject": "math", "count": 1},
            format="json",
        )
        assert resp.status_code == 200
        assert resp.data["usage"]["total_tokens"] == 1200
        assert resp.data["cost"] == 3
        user.refresh_from_db()
        assert user.credits == 97
        usage_row = TokenUsage.objects.get(capability="text")
        assert usage_row.owner_id == user.id
        assert TokenUsage.objects.filter(capability="text").count() == 1

    def test_generate_without_credits_returns_402(self, auth_client, user):
        user.credits = 0
        user.save(update_fields=["credits"])

        resp = auth_client.post(
            "/api/quests/generate/",
            {"grade": "CE1", "subject": "math", "count": 1},
            format="json",
        )
        assert resp.status_code == 402
        assert resp.data["code"] == "NO_CREDITS"
