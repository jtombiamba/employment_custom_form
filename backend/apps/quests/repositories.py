"""Write-side persistence helpers for quest AI usage and sharing.

Queries that only read belong in :mod:`apps.quests.selectors`; this module
holds the writes so services and tasks never touch the ORM directly.
"""

from django.utils import timezone

from apps.accounts.models import Child
from apps.quests.models import (
    Challenge,
    Playthrough,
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
    owner_id=None,
) -> TokenUsage:
    """Record one AI call's token/character usage."""
    return TokenUsage.objects.create(
        challenge=challenge,
        owner_id=owner_id,
        capability=capability,
        provider=provider,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        estimated_chars=estimated_chars,
    )


def create_share_link(
    *, quest_version: QuestVersion, child: Child, pin: str | None = None
) -> QuestShareLink:
    """Mint a single per-child share link for a published version.

    Generates a unique 6-digit ``pin`` when none is provided.
    """
    if pin is None:
        pin = QuestShareLink._generate_unique_pin()
    return QuestShareLink.objects.create(
        quest_version=quest_version, child=child, pin=pin
    )


def revoke_share_links(quest_version: QuestVersion) -> int:
    """Delete every share link of ``quest_version`` (used on re-publish)."""
    return QuestShareLink.objects.filter(quest_version=quest_version).delete()[0]


def revoke_quest_share_links(quest_id) -> int:
    """Delete every share link belonging to any version of ``quest_id``."""
    return QuestShareLink.objects.filter(quest_version__quest_id=quest_id).delete()[0]


def create_playthrough(
    *, quest: Quest, quest_version: QuestVersion, child: Child | None = None
) -> Playthrough:
    """Start a playthrough, snapshotting the child's name when linked."""
    return Playthrough.objects.create(
        quest=quest,
        quest_version=quest_version,
        child=child,
        child_name=child.name if child else "",
    )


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


def update_challenge_audio(
    challenge_id,
    *,
    audio_url: str | None = None,
    hint_audio_url: str | None = None,
    audio_status: str | None = None,
) -> int:
    """Persist audio fields for a challenge; only non-``None`` values are set."""
    updates = {}
    if audio_url is not None:
        updates["audio_url"] = audio_url
    if hint_audio_url is not None:
        updates["hint_audio_url"] = hint_audio_url
    if audio_status is not None:
        updates["audio_status"] = audio_status
    if not updates:
        return 0
    return Challenge.objects.filter(id=challenge_id).update(**updates)
