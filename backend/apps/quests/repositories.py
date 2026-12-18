"""Write-side persistence helpers for quest AI usage.

Queries that only read belong in :mod:`apps.quests.selectors`; this module
holds the writes so services and tasks never touch the ORM directly.
"""

from apps.quests.models import Challenge, TokenUsage


def create_token_usage(
    *,
    challenge: Challenge | None,
    capability: str,
    provider: str,
    prompt_tokens: int,
    completion_tokens: int,
    total_tokens: int,
    estimated_chars: int,
) -> TokenUsage:
    """Record one AI call's token/character usage."""
    return TokenUsage.objects.create(
        challenge=challenge,
        capability=capability,
        provider=provider,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        estimated_chars=estimated_chars,
    )
