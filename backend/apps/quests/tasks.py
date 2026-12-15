import logging

from celery import shared_task

from apps.quests.models import Challenge
from apps.quests.services.audio_storage import store_audio
from apps.quests.services.tts import TTSSynthesisError, synthesize

logger = logging.getLogger(__name__)


def _synthesize_and_store(text, key):
    """Synthesize ``text`` and store it under ``key``, returning the key.

    Returns an empty string when there is no text or TTS is unavailable so the
    frontend can fall back to browser ``speechSynthesis``.
    """
    if not text:
        return ""
    try:
        audio = synthesize(text)
    except TTSSynthesisError:
        logger.info("Celery task skipped key=%s reason=tts_unavailable", key)
        return ""
    store_audio(key, audio)
    return key


@shared_task
def generate_challenge_audio(challenge_id):
    """Synthesize narration and hint audio for a challenge and store them.

    When no real TTS provider is configured (mock), synthesis is skipped and
    ``audio_url`` / ``hint_audio_url`` are left empty so the frontend falls
    back to browser ``speechSynthesis``.

    The stored values are bucket keys (``tts/{version}/{challenge}.mp3``), not
    full URLs; they are resolved to presigned URLs when the quest is served.
    """
    logger.info(
        "Celery task started name=generate_challenge_audio challenge_id=%s",
        challenge_id,
    )
    challenge = Challenge.objects.get(id=challenge_id)

    updates = {}
    narration_text = challenge.spoken_text or challenge.display_text
    if narration_text:
        updates["audio_url"] = _synthesize_and_store(
            narration_text, f"tts/{challenge.quest_version_id}/{challenge_id}.mp3"
        )
    if challenge.hint_text:
        updates["hint_audio_url"] = _synthesize_and_store(
            challenge.hint_text,
            f"tts/{challenge.quest_version_id}/{challenge_id}-hint.mp3",
        )

    if not updates:
        logger.info("Celery task skipped challenge_id=%s reason=no_text", challenge_id)
        return f"No text for challenge {challenge_id}"

    for field, value in updates.items():
        setattr(challenge, field, value)
        logger.info(
            "Celery task storing field=%s length=%d value=%r",
            field,
            len(value),
            value[:120],
        )
        if len(value) > 255:
            logger.error(
                "Celery task field too long field=%s length=%d value=%r",
                field,
                len(value),
                value,
            )
    challenge.save(update_fields=list(updates))
    logger.info(
        "Celery task succeeded name=generate_challenge_audio challenge_id=%s %s",
        challenge_id,
        {field: value or "" for field, value in updates.items()},
    )
    return updates


@shared_task
def generate_quest_audio(version_id):
    """Synthesize narration for every challenge in a quest version."""
    challenges = Challenge.objects.filter(quest_version_id=version_id)
    challenge_count = challenges.count()
    logger.info(
        "Celery task started name=generate_quest_audio version_id=%s challenges=%s",
        version_id,
        challenge_count,
    )
    for challenge in challenges:
        generate_challenge_audio(challenge.id)
    logger.info(
        "Celery task succeeded name=generate_quest_audio version_id=%s challenges=%s",
        version_id,
        challenge_count,
    )
    return f"Generated audio for {challenge_count} challenges"
