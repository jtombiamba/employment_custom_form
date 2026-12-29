"""Read-only DB query helpers for the public quest play API."""

import uuid

from django.db.models import Count, Max, Q, QuerySet, Sum, Value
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


def list_published_share_links(quest: Quest) -> list[QuestShareLink]:
    """Return the share links of the quest's latest published version, if any."""
    published = (
        quest.versions.filter(status="published").order_by("-version_number").first()
    )
    if published is None:
        return []
    return list(published.share_links.select_related("child").order_by("created_at"))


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


def count_challenges(quest_version) -> int:
    """Return how many challenges a quest version currently holds."""
    return Challenge.objects.filter(quest_version=quest_version).count()


def get_next_challenge_order(quest_version) -> int:
    """Return the next ``order_index`` to assign a challenge in ``quest_version``."""
    max_order = Challenge.objects.filter(quest_version=quest_version).aggregate(
        max_order=Max("order_index")
    )["max_order"]
    return (max_order or 0) + 1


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


def get_owner_usage_rows(owner_id) -> list[TokenUsage]:
    """Return a quest owner's AI usage rows, newest first."""
    return list(TokenUsage.objects.filter(owner_id=owner_id).order_by("-created_at"))


def token_usage_metrics() -> list[dict]:
    """Return aggregated AI usage per ``(capability, provider)``.

    Each row carries the call count and summed token columns so metric
    collectors can expose counters without running their own aggregation.
    """
    return list(
        TokenUsage.objects.values("capability", "provider")
        .annotate(
            calls=Count("id"),
            tokens=Sum("total_tokens"),
            prompt_tokens=Sum("prompt_tokens"),
            completion_tokens=Sum("completion_tokens"),
        )
        .order_by("capability", "provider")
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


def get_challenge_for_audio(challenge_id) -> Challenge:
    """Return a challenge with its version/quest (for TTS narration jobs)."""
    return Challenge.objects.select_related("quest_version__quest").get(id=challenge_id)


def version_has_pending_audio(version_id) -> bool:
    """Return True when any challenge of ``version_id`` still awaits its audio."""
    return Challenge.objects.filter(
        quest_version_id=version_id, audio_status="pending"
    ).exists()


def get_audio_status_counts(version_id) -> dict[str, int]:
    """Return per-status audio counts for a version, plus the total."""
    rows = (
        Challenge.objects.filter(quest_version_id=version_id)
        .values("audio_status")
        .annotate(n=Count("id"))
    )
    counts = {row["audio_status"]: row["n"] for row in rows}
    return {
        "pending": counts.get("pending", 0),
        "ready": counts.get("ready", 0),
        "skipped": counts.get("skipped", 0),
        "failed": counts.get("failed", 0),
        "total": sum(counts.values()),
    }


def get_quest_version_for_notify(version_id) -> QuestVersion:
    """Return a version with its quest owner (for completion notifications)."""
    return QuestVersion.objects.select_related("quest__owner").get(id=version_id)
