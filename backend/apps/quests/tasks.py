from celery import shared_task

from .models import Challenge
from .services.audio_storage import audio_url, store_audio
from .services.tts import TTSSynthesisError, synthesize


@shared_task
def generate_challenge_audio(challenge_id):
    """Synthesize narration for a challenge and store it, then set audio_url.

    When no real TTS provider is configured (mock), synthesis is skipped and
    ``audio_url`` is left empty so the frontend falls back to browser
    ``speechSynthesis``.
    """
    challenge = Challenge.objects.get(id=challenge_id)
    text = challenge.spoken_text or challenge.display_text
    if not text:
        return f"No text for challenge {challenge_id}"

    try:
        audio = synthesize(text)
    except TTSSynthesisError:
        return f"Skipped audio for challenge {challenge_id} (TTS unavailable)"

    key = f"tts/{challenge.quest_version_id}/{challenge_id}.mp3"
    store_audio(key, audio)

    challenge.audio_url = audio_url(key)
    challenge.save(update_fields=["audio_url"])
    return challenge.audio_url


@shared_task
def generate_quest_audio(version_id):
    """Synthesize narration for every challenge in a quest version."""
    challenges = Challenge.objects.filter(quest_version_id=version_id)
    for challenge in challenges:
        generate_challenge_audio(challenge.id)
    return f"Generated audio for {challenges.count()} challenges"
