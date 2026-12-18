import logging

from apps.jobs.handlers import register
from apps.quests.models import Challenge
from apps.quests.services.audio_storage import store_audio
from apps.quests.services.billing import bill_tts_usage
from apps.quests.services.providers import provider_name
from apps.quests.services.tts import TTSUnavailable, synthesize
from apps.quests.services.usage import Usage

logger = logging.getLogger(__name__)


def _synthesize_and_store(text: str, key: str) -> tuple[str, Usage]:
    """Synthesize ``text`` and store it under ``key``.

    Returns ``(key, usage)`` where ``key`` is empty when there is no text or TTS
    is unconfigured (mock) so the frontend can fall back to browser
    ``speechSynthesis``. Transient provider failures (rate-limit, 5xx, network)
    propagate so the job is retried by the outbox instead of silently losing
    audio.
    """
    if not text:
        return "", Usage()
    try:
        audio, usage = synthesize(text)
    except TTSUnavailable:
        logger.info("TTS skipped key=%s reason=tts_unavailable", key)
        return "", Usage()
    store_audio(key, audio)
    return key, usage


@register("quests.generate_challenge_audio")
def generate_challenge_audio(challenge_id: str) -> dict[str, str] | str:
    """Synthesize narration and hint audio for a challenge and store them.

    When no real TTS provider is configured (mock), synthesis is skipped and
    ``audio_url`` / ``hint_audio_url`` are left empty so the frontend falls
    back to browser ``speechSynthesis``.

    The stored values are bucket keys (``tts/{version}/{challenge}.mp3``), not
    full URLs; they are resolved to presigned URLs when the quest is served.

    Idempotent: re-running overwrites the same object keys, so a retried job
    never produces duplicates.
    """
    logger.info(
        "TTS job started name=generate_challenge_audio challenge_id=%s",
        challenge_id,
    )
    challenge = Challenge.objects.select_related("quest_version__quest").get(
        id=challenge_id
    )

    updates = {}
    narration_text = challenge.spoken_text or challenge.display_text
    narration_key, narration_usage = _synthesize_and_store(
        narration_text, f"tts/{challenge.quest_version_id}/{challenge_id}.mp3"
    )
    if narration_key:
        updates["audio_url"] = narration_key
    hint_key, hint_usage = _synthesize_and_store(
        challenge.hint_text,
        f"tts/{challenge.quest_version_id}/{challenge_id}-hint.mp3",
    )
    if hint_key:
        updates["hint_audio_url"] = hint_key

    if not updates:
        logger.info("TTS job skipped challenge_id=%s reason=no_text", challenge_id)
        return f"No text for challenge {challenge_id}"

    combined_usage = Usage(
        prompt_tokens=narration_usage.prompt_tokens + hint_usage.prompt_tokens,
        completion_tokens=(
            narration_usage.completion_tokens + hint_usage.completion_tokens
        ),
        estimated_chars=narration_usage.estimated_chars + hint_usage.estimated_chars,
    )
    cost = bill_tts_usage(
        challenge=challenge,
        owner_id=challenge.quest_version.quest.owner_id,
        provider=provider_name("tts"),
        usage=combined_usage,
    )
    logger.info(
        "TTS job usage challenge_id=%s tokens=%s chars=%s cost=%s",
        challenge_id,
        combined_usage.total_tokens,
        combined_usage.estimated_chars,
        cost,
    )

    for field, value in updates.items():
        setattr(challenge, field, value)
        logger.info(
            "TTS job storing field=%s length=%d value=%r",
            field,
            len(value),
            value[:120],
        )
        if len(value) > 255:
            logger.error(
                "TTS job field too long field=%s length=%d value=%r",
                field,
                len(value),
                value,
            )
    challenge.save(update_fields=list(updates))
    logger.info(
        "TTS job succeeded name=generate_challenge_audio challenge_id=%s %s",
        challenge_id,
        {field: value or "" for field, value in updates.items()},
    )
    return updates
