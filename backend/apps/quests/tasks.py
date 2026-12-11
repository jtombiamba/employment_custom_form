import logging

from celery import shared_task

from .models import Challenge
from .services.audio_storage import audio_url, store_audio
from .services.tts import TTSSynthesisError, synthesize

logger = logging.getLogger(__name__)


@shared_task
def generate_challenge_audio(challenge_id):
    """Synthesize narration for a challenge and store it, then set audio_url.

    When no real TTS provider is configured (mock), synthesis is skipped and
    ``audio_url`` is left empty so the frontend falls back to browser
    ``speechSynthesis``.
    """
    logger.info(
        "Celery task started name=generate_challenge_audio challenge_id=%s",
        challenge_id,
    )
    challenge = Challenge.objects.get(id=challenge_id)
    text = challenge.spoken_text or challenge.display_text
    if not text:
        logger.info("Celery task skipped challenge_id=%s reason=no_text", challenge_id)
        return f"No text for challenge {challenge_id}"

    try:
        audio = synthesize(text)
    except TTSSynthesisError:
        logger.info(
            "Celery task skipped challenge_id=%s reason=tts_unavailable", challenge_id
        )
        return f"Skipped audio for challenge {challenge_id} (TTS unavailable)"

    key = f"tts/{challenge.quest_version_id}/{challenge_id}.mp3"
    store_audio(key, audio)

    challenge.audio_url = audio_url(key)
    challenge.save(update_fields=["audio_url"])
    logger.info(
        "Celery task succeeded name=generate_challenge_audio challenge_id=%s audio_url=%s",
        challenge_id,
        challenge.audio_url,
    )
    return challenge.audio_url


@shared_task
def generate_quest_audio(version_id):
    """Synthesize narration for every challenge in a quest version."""
    challenges = Challenge.objects.filter(quest_version_id=version_id)
    logger.info(
        "Celery task started name=generate_quest_audio version_id=%s challenges=%s",
        version_id,
        challenges.count(),
    )
    for challenge in challenges:
        generate_challenge_audio(challenge.id)
    logger.info(
        "Celery task succeeded name=generate_quest_audio version_id=%s challenges=%s",
        version_id,
        challenges.count(),
    )
    return f"Generated audio for {challenges.count()} challenges"
