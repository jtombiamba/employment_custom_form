import logging

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags

from apps.jobs.handlers import register
from apps.quests import repositories, selectors
from apps.quests.services.audio_storage import store_audio
from apps.quests.services.billing import bill_tts_usage
from apps.quests.services.providers import provider_name
from apps.quests.services.tts import TTSUnavailable, synthesize
from apps.quests.services.tts_notify import maybe_enqueue_tts_complete_notification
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
def generate_challenge_audio(challenge_id: str) -> dict[str, str]:
    """Synthesize narration and hint audio for a challenge and store them.

    When no real TTS provider is configured (mock), synthesis is skipped and
    ``audio_url`` / ``hint_audio_url`` are left empty so the frontend falls
    back to browser ``speechSynthesis``. The challenge's ``audio_status`` is set
    to ``ready`` (audio stored) or ``skipped`` (nothing to synthesize) so the
    version's completion notification can fire once every challenge is terminal.

    Idempotent: re-running overwrites the same object keys, so a retried job
    never produces duplicates.
    """
    logger.info(
        "TTS job started name=generate_challenge_audio challenge_id=%s",
        challenge_id,
    )
    challenge = selectors.get_challenge_for_audio(challenge_id)

    narration_text = challenge.spoken_text or challenge.display_text
    narration_key, narration_usage = _synthesize_and_store(
        narration_text, f"tts/{challenge.quest_version_id}/{challenge_id}.mp3"
    )
    hint_key, hint_usage = _synthesize_and_store(
        challenge.hint_text,
        f"tts/{challenge.quest_version_id}/{challenge_id}-hint.mp3",
    )

    audio_status = "ready" if (narration_key or hint_key) else "skipped"
    combined_usage = Usage(
        prompt_tokens=narration_usage.prompt_tokens + hint_usage.prompt_tokens,
        completion_tokens=(
            narration_usage.completion_tokens + hint_usage.completion_tokens
        ),
        estimated_chars=narration_usage.estimated_chars + hint_usage.estimated_chars,
    )

    if combined_usage.total_tokens > 0:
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

    repositories.update_challenge_audio(
        challenge.id,
        audio_url=narration_key or None,
        hint_audio_url=hint_key or None,
        audio_status=audio_status,
    )
    maybe_enqueue_tts_complete_notification(challenge.quest_version_id)
    logger.info(
        "TTS job succeeded name=generate_challenge_audio challenge_id=%s status=%s",
        challenge_id,
        audio_status,
    )
    return {
        "audio_url": narration_key,
        "hint_audio_url": hint_key,
        "audio_status": audio_status,
    }


@register("quests.generate_challenge_audio__dead")
def generate_challenge_audio_dead(challenge_id: str) -> None:
    """Mark a challenge's audio failed when its synthesis job is dead-lettered.

    Runs the same completion check so the owner still gets notified (with a
    failure summary) rather than waiting forever for a challenge that can never
    finish.
    """
    challenge = selectors.get_challenge_for_audio(challenge_id)
    repositories.update_challenge_audio(challenge.id, audio_status="failed")
    logger.warning("TTS job dead challenge_id=%s", challenge_id)
    maybe_enqueue_tts_complete_notification(challenge.quest_version_id)


@register("quests.notify_tts_complete")
def notify_tts_complete(version_id: str) -> None:
    """Email the quest owner that a version's narration finished."""
    version = selectors.get_quest_version_for_notify(version_id)
    counts = selectors.get_audio_status_counts(version_id)

    context = {
        "quest_title": version.quest.title,
        "version_number": version.version_number,
        "total": counts["total"],
        "ready": counts["ready"],
        "skipped": counts["skipped"],
        "failed": counts["failed"],
    }
    subject = (
        f"Votre quête « {version.quest.title} » : narration terminée avec erreurs"
        if counts["failed"]
        else f"Votre quête « {version.quest.title} » : narration prête"
    )

    html_message = render_to_string("emails/tts_complete.html", context)
    plain_message = strip_tags(html_message)
    send_mail(
        subject=subject,
        message=plain_message,
        html_message=html_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[version.quest.owner.email],
        fail_silently=False,
    )
    logger.info(
        "TTS completion email sent version_id=%s to=%s",
        version_id,
        version.quest.owner.email,
    )
