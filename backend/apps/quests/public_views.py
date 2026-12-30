import uuid

from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.metrics.metrics import record_attempt, record_playthrough_created
from apps.quests.models import Attempt
from apps.quests.repositories import create_playthrough
from apps.quests.selectors import (
    get_active_playthrough,
    get_challenge,
    get_share_link,
)
from apps.quests.services.attempts import submit_attempt
from apps.quests.services.audio_storage import audio_url
from apps.quests.services.errors import PublicQuestError
from apps.quests.services.recognize import (
    HandwritingRecognitionError,
    VisionUnavailable,
)
from config.tracing import set_span_attribute


class AttemptSubmitSerializer(serializers.Serializer):
    challenge_id = serializers.UUIDField()
    answer = serializers.CharField(required=False, allow_blank=True, default="")


class AttemptSkipSerializer(serializers.Serializer):
    challenge_id = serializers.UUIDField()


class PublicQuestView(APIView):
    """Public endpoint: a child accesses a quest by PIN."""

    permission_classes = (AllowAny,)

    def get(self, request: Request, pin: str) -> Response:
        link = get_share_link(pin)
        version = link.quest_version
        quest = version.quest
        challenges = version.challenges.all().prefetch_related("options")
        return Response(
            {
                "quest_id": str(quest.id),
                "title": quest.title,
                "theme": quest.theme,
                "target_grade": quest.target_grade,
                "child_id": str(link.child_id),
                "child_name": link.child.name,
                "settings": quest.settings,
                "challenges": [
                    {
                        "id": str(c.id),
                        "order_index": c.order_index,
                        "subject": c.subject,
                        "topic": c.topic,
                        "input_type": c.input_type,
                        "display_text": c.display_text,
                        "spoken_text": c.spoken_text,
                        "audio_url": audio_url(c.audio_url) if c.audio_url else "",
                        "hint_text": c.hint_text,
                        "hint_audio_url": (
                            audio_url(c.hint_audio_url) if c.hint_audio_url else ""
                        ),
                        "show_letter_boxes": c.show_letter_boxes,
                        "points": c.points,
                        "options": [
                            {
                                "id": str(o.id),
                                "order_index": o.order_index,
                                "label": o.label,
                                "value": o.value,
                                "icon": o.icon,
                            }
                            for o in c.options.all()
                        ],
                    }
                    for c in challenges
                ],
            }
        )


class PublicPlaythroughCreateView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request: Request, pin: str) -> Response:
        link = get_share_link(pin)
        playthrough = create_playthrough(
            quest=link.quest_version.quest,
            quest_version=link.quest_version,
            child=link.child,
        )
        record_playthrough_created()
        return Response({"playthrough_id": str(playthrough.id)})


class PublicAttemptSubmitView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request: Request, playthrough_id: uuid.UUID) -> Response:
        playthrough = get_active_playthrough(playthrough_id)
        serializer = AttemptSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        set_span_attribute("api.endpoint", "attempt.submit")
        set_span_attribute("api.playthrough_id", str(playthrough_id))

        challenge = get_challenge(
            playthrough, serializer.validated_data["challenge_id"]
        )
        if challenge is None:
            raise NotFound("Défi introuvable.")

        set_span_attribute("api.challenge_id", str(challenge.id))
        set_span_attribute("api.input_type", challenge.input_type)

        try:
            result = submit_attempt(
                playthrough=playthrough,
                challenge=challenge,
                answer=serializer.validated_data["answer"],
                image=request.FILES.get("image"),
            )
        except VisionUnavailable as exc:
            return Response(
                {"detail": str(exc), "code": "AI_UNAVAILABLE"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        except HandwritingRecognitionError as exc:
            return Response(
                {"detail": str(exc), "code": "HANDWRITING_RECOGNITION_FAILED"},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        except PublicQuestError as exc:
            return Response(
                {"detail": exc.detail, "code": exc.code},
                status=exc.status_code,
            )

        return Response(result)


class PublicAttemptSkipView(APIView):
    """Public endpoint: skip a challenge that cannot be answered.

    Records the skip as an ``Attempt`` with ``skipped=True`` and zero points so
    it is tracked in the report without counting as a wrong answer, then lets
    the child move on instead of blocking the quest.
    """

    permission_classes = (AllowAny,)

    def post(self, request: Request, playthrough_id: uuid.UUID) -> Response:
        playthrough = get_active_playthrough(playthrough_id)
        serializer = AttemptSkipSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        challenge = get_challenge(
            playthrough, serializer.validated_data["challenge_id"]
        )
        if challenge is None:
            raise NotFound("Défi introuvable.")

        retry_count = Attempt.objects.filter(
            playthrough=playthrough, challenge=challenge
        ).count()

        Attempt.objects.create(
            playthrough=playthrough,
            challenge=challenge,
            is_correct=False,
            answered_value="",
            points_awarded=0,
            retry_count=retry_count,
            skipped=True,
        )
        record_attempt("skipped")

        return Response(
            {
                "skipped": True,
                "is_correct": False,
                "points_awarded": 0,
                "score": playthrough.score,
                "correct_answer": challenge.expected_answer,
                "feedback": "Question passée.",
            }
        )


class PublicPlaythroughCompleteView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request: Request, playthrough_id: uuid.UUID) -> Response:
        playthrough = get_active_playthrough(playthrough_id)
        playthrough.status = "completed"
        playthrough.completed_at = timezone.now()
        playthrough.save(update_fields=["status", "completed_at"])

        version = playthrough.quest_version or playthrough.quest.versions.first()
        total_points = sum(c.points for c in version.challenges.all())
        return Response(
            {
                "score": playthrough.score,
                "total_points": total_points,
                "message": "Quête terminée !",
            }
        )
