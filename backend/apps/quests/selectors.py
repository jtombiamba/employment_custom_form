"""Read-only DB query helpers for the public quest play API."""

from rest_framework.exceptions import NotFound, PermissionDenied

from apps.quests.models import Attempt, Challenge, Playthrough, QuestVersion


def get_published_version(pin):
    """Return the published, non-archived quest version for ``pin``."""
    try:
        return QuestVersion.objects.select_related("quest").get(
            share_pin=pin,
            status="published",
            quest__is_archived=False,
        )
    except QuestVersion.DoesNotExist:
        raise NotFound("Quête introuvable.") from None


def get_active_playthrough(playthrough_id):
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


def get_challenge(playthrough, challenge_id):
    """Return the challenge belonging to the playthrough's version, if any."""
    return Challenge.objects.filter(
        id=challenge_id, quest_version=playthrough.quest_version
    ).first()


def count_previous_attempts(playthrough, challenge):
    """Return how many attempts already exist for this challenge."""
    return Attempt.objects.filter(playthrough=playthrough, challenge=challenge).count()
