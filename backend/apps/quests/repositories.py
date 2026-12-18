"""Write-side persistence helpers for quest AI usage and sharing.

Queries that only read belong in :mod:`apps.quests.selectors`; this module
holds the writes so services and tasks never touch the ORM directly.
"""

from django.utils import timezone

from apps.accounts.models import Child
from apps.quests.models import (
    Challenge,
    Quest,
    QuestShareLink,
    QuestVersion,
    TokenUsage,
)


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


def create_share_link(
    *, quest_version: QuestVersion, child: Child, pin: str
) -> QuestShareLink:
    """Mint a single per-child share link for a published version."""
    return QuestShareLink.objects.create(
        quest_version=quest_version, child=child, pin=pin
    )


def revoke_share_links(quest_version: QuestVersion) -> int:
    """Delete every share link of ``quest_version`` (used on re-publish)."""
    return QuestShareLink.objects.filter(quest_version=quest_version).delete()[0]


def archive_published_versions(quest_id) -> int:
    """Mark every published version of a quest as archived."""
    return QuestVersion.objects.filter(quest_id=quest_id, status="published").update(
        status="archived"
    )


def mark_version_published(version_id, published_at=None) -> int:
    """Flip a version to published and stamp its publication time."""
    return QuestVersion.objects.filter(id=version_id).update(
        status="published", published_at=published_at or timezone.now()
    )


def mark_quest_published(quest_id, published_at=None) -> int:
    """Flip a quest to published and stamp its publication time."""
    return Quest.objects.filter(id=quest_id).update(
        status="published", published_at=published_at or timezone.now()
    )
