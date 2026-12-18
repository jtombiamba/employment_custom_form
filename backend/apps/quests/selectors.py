"""Read-only DB query helpers for the public quest play API."""

import uuid

from django.db.models import Q, QuerySet, Sum, Value
from django.db.models.functions import Coalesce
from rest_framework.exceptions import NotFound, PermissionDenied

from apps.quests.models import (
    Attempt,
    Challenge,
    Playthrough,
    Quest,
    QuestShareLink,
    QuestVersion,
    TokenUsage,
)


def get_published_version(pin: str) -> QuestVersion:
    """Return the published, non-archived quest version for ``pin``."""
    try:
        return QuestVersion.objects.select_related("quest").get(
            share_pin=pin,
            status="published",
            quest__is_archived=False,
        )
    except QuestVersion.DoesNotExist:
        raise NotFound("Quête introuvable.") from None


def get_share_link(pin: str) -> QuestShareLink:
    """Return the active per-child share link for ``pin``, if any."""
    try:
        return QuestShareLink.objects.select_related(
            "quest_version", "quest_version__quest", "child"
        ).get(
            pin=pin,
            quest_version__status="published",
            quest_version__quest__is_archived=False,
            child__is_active=True,
        )
    except QuestShareLink.DoesNotExist:
        raise NotFound("Quête introuvable.") from None


def get_active_playthrough(playthrough_id: uuid.UUID) -> Playthrough:
    """Return an in-progress playthrough or raise the matching API error."""
    try:
        playthrough = Playthrough.objects.select_related("quest", "quest_version").get(
            id=playthrough_id
        )
    except Playthrough.DoesNotExist:
        raise NotFound("Partie introuvable.") from None
    if playthrough.status == "completed":
        raise PermissionDenied("Cette partie est déjà terminée.")
    return playthrough


def get_challenge(
    playthrough: Playthrough, challenge_id: uuid.UUID
) -> Challenge | None:
    """Return the challenge belonging to the playthrough's version, if any."""
    return Challenge.objects.filter(
        id=challenge_id, quest_version=playthrough.quest_version
    ).first()


def count_previous_attempts(playthrough: Playthrough, challenge: Challenge) -> int:
    """Return how many attempts already exist for this challenge."""
    return Attempt.objects.filter(playthrough=playthrough, challenge=challenge).count()


def get_report_challenges(quest: Quest) -> list[Challenge]:
    """Return the challenges of the latest published version, if any."""
    published = (
        quest.versions.filter(status="published").order_by("-version_number").first()
    )
    return list(published.challenges.all()) if published else []


def get_report_attempts(quest: Quest) -> list[Attempt]:
    """Return every attempt recorded against a quest's challenges."""
    return list(
        Attempt.objects.filter(challenge__quest_version__quest=quest).select_related(
            "challenge"
        )
    )


def get_report_playthroughs(quest: Quest) -> list[Playthrough]:
    """Return every playthrough of a quest (completed or in progress)."""
    return list(quest.playthroughs.all())


def get_owned_playthrough(
    playthrough_id: uuid.UUID, *, quest_id: uuid.UUID, user_id: uuid.UUID
) -> Playthrough:
    """Return a playthrough owned by ``user_id`` or raise NotFound."""
    try:
        return Playthrough.objects.select_related("quest", "quest_version").get(
            id=playthrough_id, quest_id=quest_id, quest__owner_id=user_id
        )
    except Playthrough.DoesNotExist:
        raise NotFound("Partie introuvable.") from None


def get_playthrough_challenges(playthrough: Playthrough) -> list[Challenge]:
    """Return the challenges of the playthrough's version, ordered by index."""
    version = playthrough.quest_version
    if version is None:
        version = (
            playthrough.quest.versions.filter(status="published")
            .order_by("-version_number")
            .first()
        )
    if version is None:
        return []
    return list(version.challenges.all().order_by("order_index"))


def get_playthrough_attempts(playthrough: Playthrough) -> list[Attempt]:
    """Return a playthrough's attempts chronologically, with their challenge."""
    return list(
        Attempt.objects.filter(playthrough=playthrough)
        .select_related("challenge")
        .order_by("created_at", "id")
    )


def challenge_has_tts_usage(challenge: Challenge) -> bool:
    """Return True when TTS usage has already been recorded for ``challenge``."""
    return TokenUsage.objects.filter(challenge=challenge, capability="tts").exists()


def get_tts_total_tokens(challenge: Challenge) -> int:
    """Return the total TTS tokens recorded for ``challenge`` (0 when none)."""
    return (
        TokenUsage.objects.filter(challenge=challenge, capability="tts").aggregate(
            total=Sum("total_tokens")
        )["total"]
        or 0
    )


def challenges_with_tts_tokens() -> QuerySet[Challenge]:
    """Return challenges annotated with ``tts_total`` (sum of TTS token usage)."""
    return Challenge.objects.annotate(
        tts_total=Coalesce(
            Sum(
                "token_usages__total_tokens",
                filter=Q(token_usages__capability="tts"),
            ),
            Value(0),
        )
    )
