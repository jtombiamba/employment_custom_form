"""AI usage billing: record usage and charge the quest owner's credit balance.

Orchestration only — all database access goes through
:mod:`apps.quests.repositories` / :mod:`apps.quests.selectors` and credit
pricing/debiting through :mod:`apps.accounts.services.credits`.
"""

from django.db import transaction

from apps.accounts.services import credits
from apps.quests import repositories, selectors
from apps.quests.models import Challenge
from apps.quests.services.usage import Usage


def record_usage(
    *,
    challenge: Challenge | None,
    capability: str,
    provider: str,
    usage: Usage,
    owner_id,
) -> None:
    """Persist a usage record without charging any credit."""
    repositories.create_token_usage(
        challenge=challenge,
        owner_id=owner_id,
        capability=capability,
        provider=provider,
        prompt_tokens=usage.prompt_tokens,
        completion_tokens=usage.completion_tokens,
        total_tokens=usage.total_tokens,
        estimated_chars=usage.estimated_chars,
    )


def bill_tts_usage(
    *, challenge: Challenge, owner_id, provider: str, usage: Usage
) -> int:
    """Record TTS usage and charge the owner, exactly once per challenge.

    Recording and debiting share a transaction so a failed debit never leaves a
    usage row behind (which would otherwise skip the charge on the job's retry).
    A challenge that already has a TTS usage record is not charged again, making
    the durable job safe to retry.
    """
    if usage.total_tokens <= 0:
        return 0
    with transaction.atomic():
        if selectors.challenge_has_tts_usage(challenge):
            return 0
        repositories.create_token_usage(
            challenge=challenge,
            owner_id=owner_id,
            capability="tts",
            provider=provider,
            prompt_tokens=usage.prompt_tokens,
            completion_tokens=usage.completion_tokens,
            total_tokens=usage.total_tokens,
            estimated_chars=usage.estimated_chars,
        )
        cost = credits.credit_cost_for_tokens(usage.total_tokens)
        credits.require_credit(owner_id, amount=cost)
    return cost
