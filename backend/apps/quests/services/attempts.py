"""Orchestration for submitting a child's answer attempt on a challenge."""

import logging

from django.conf import settings
from django.core.files.uploadedfile import UploadedFile

from apps.accounts.services.credits import require_credit
from apps.metrics.metrics import record_attempt
from apps.quests.models import Attempt, Challenge, Playthrough
from apps.quests.selectors import count_previous_attempts
from apps.quests.services.billing import record_usage
from apps.quests.services.errors import ImageRequiredError, ImageTooLargeError
from apps.quests.services.grading import grade_answer
from apps.quests.services.image_storage import store_handwriting_image
from apps.quests.services.providers import provider_name
from apps.quests.services.recognize import recognize
from apps.quests.services.usage import Usage
from apps.quests.types import AttemptResult
from config.tracing import service_span

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 5
MAX_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MB

IMAGE_INPUT_TYPES = ("handwriting_pad", "dictee")

CORRECT_FEEDBACK = "Bravo, bonne réponse ! 🎉"
WRONG_FEEDBACK = "Pas tout à fait, réessaie ! 💪"


def submit_attempt(
    *,
    playthrough: Playthrough,
    challenge: Challenge,
    answer: str,
    image: UploadedFile | None = None,
) -> AttemptResult:
    """Grade and record an answer, returning the response payload.

    Raises :class:`~apps.quests.services.errors.PublicQuestError` subclasses
    for invalid input, and propagates provider errors (``VisionUnavailable`` /
    ``HandwritingRecognitionError``) for the view to map to HTTP codes.
    """
    retry_count = count_previous_attempts(playthrough, challenge)

    with service_span(
        "service.submit_attempt",
        attributes={
            "service.challenge_id": str(challenge.id),
            "service.input_type": challenge.input_type,
            "service.retry_count": retry_count,
        },
    ) as span:
        if challenge.input_type in IMAGE_INPUT_TYPES and retry_count >= MAX_ATTEMPTS:
            span.set_attribute("service.auto_failed", True)
            return _auto_fail(playthrough, challenge)

        transcribed_text = None
        image_bytes = None

        if challenge.input_type in IMAGE_INPUT_TYPES:
            if image is None:
                raise ImageRequiredError("Une image manuscrite est requise.")
            if image.size > MAX_IMAGE_BYTES:
                raise ImageTooLargeError("L'image est trop lourde (2 Mo maximum).")
            image_bytes = image.read()
            require_credit(playthrough.quest.owner_id)
            result = recognize(
                image_bytes,
                recognition_mode=challenge.recognition_mode,
                expected_answer=challenge.expected_answer,
            )
            transcribed_text = result["transcribed_text"]
            answer = transcribed_text
            record_usage(
                challenge=challenge,
                capability="vision",
                provider=provider_name("vision"),
                usage=Usage(),
                owner_id=playthrough.quest.owner_id,
            )

        is_correct = grade_answer(challenge, answer)
        points_awarded = challenge.points if is_correct else 0

        attempt = Attempt.objects.create(
            playthrough=playthrough,
            challenge=challenge,
            is_correct=is_correct,
            answered_value=answer,
            points_awarded=points_awarded,
            retry_count=retry_count,
        )
        record_attempt("correct" if is_correct else "wrong")

        if is_correct:
            playthrough.score += points_awarded
            playthrough.save(update_fields=["score"])

        if image_bytes is not None:
            _store_image_best_effort(attempt, image_bytes)

        span.set_attribute("service.is_correct", is_correct)
        span.set_attribute("service.points", points_awarded)

        return {
            "is_correct": is_correct,
            "points_awarded": points_awarded,
            "score": playthrough.score,
            "transcribed_text": transcribed_text,
            "correct_answer": challenge.expected_answer if not is_correct else None,
            "feedback": CORRECT_FEEDBACK if is_correct else WRONG_FEEDBACK,
        }


def _auto_fail(playthrough: Playthrough, challenge: Challenge) -> AttemptResult:
    """Reveal the answer without recording another attempt once the limit hit."""
    return {
        "is_correct": False,
        "auto_failed": True,
        "points_awarded": 0,
        "score": playthrough.score,
        "transcribed_text": None,
        "correct_answer": challenge.expected_answer,
        "feedback": f"Réponse : {challenge.expected_answer}",
    }


def _store_image_best_effort(attempt: Attempt, image_bytes: bytes) -> None:
    """Persist the handwriting photo when enabled; never fail the request."""
    if not getattr(settings, "STORE_HANDWRITING_IMAGES", False):
        return
    key = f"handwriting/{attempt.playthrough_id}/{attempt.id}.png"
    try:
        stored_key = store_handwriting_image(key, image_bytes)
    except Exception:
        logger.exception("Failed to store handwriting image attempt_id=%s", attempt.id)
        return
    attempt.image_key = stored_key
    attempt.save(update_fields=["image_key"])
    logger.info("Stored handwriting image attempt_id=%s key=%s", attempt.id, stored_key)
