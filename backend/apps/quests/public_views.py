from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.quests.models import Attempt, Challenge, Playthrough, QuestVersion
from apps.quests.services.audio_storage import audio_url
from apps.quests.services.grading import grade_answer
from apps.quests.services.recognize import (
    HandwritingRecognitionError,
    VisionUnavailable,
    recognize,
)


class PlaythroughCreateSerializer(serializers.Serializer):
    child_name = serializers.CharField(required=False, allow_blank=True, default="")


class AttemptSubmitSerializer(serializers.Serializer):
    challenge_id = serializers.UUIDField()
    answer = serializers.CharField(required=False, allow_blank=True, default="")


class AttemptSkipSerializer(serializers.Serializer):
    challenge_id = serializers.UUIDField()


class PublicQuestView(APIView):
    """Public endpoint: a child accesses a quest by PIN."""

    permission_classes = (AllowAny,)

    def get(self, request, pin):
        version = self._get_version(pin)
        quest = version.quest
        challenges = version.challenges.all().prefetch_related("options")
        return Response(
            {
                "quest_id": str(quest.id),
                "title": quest.title,
                "theme": quest.theme,
                "target_grade": quest.target_grade,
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

    @staticmethod
    def _get_version(pin):
        try:
            return QuestVersion.objects.select_related("quest").get(
                share_pin=pin,
                status="published",
                quest__is_archived=False,
            )
        except QuestVersion.DoesNotExist:
            raise NotFound("Quête introuvable.")


class PublicPlaythroughCreateView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request, pin):
        version = PublicQuestView._get_version(pin)
        serializer = PlaythroughCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        playthrough = Playthrough.objects.create(
            quest=version.quest,
            quest_version=version,
            child_name=serializer.validated_data.get("child_name", ""),
        )
        return Response({"playthrough_id": str(playthrough.id)})


class PublicAttemptSubmitView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request, playthrough_id):
        playthrough = self._get_playthrough(playthrough_id)
        serializer = AttemptSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        challenge = Challenge.objects.filter(
            id=serializer.validated_data["challenge_id"],
            quest_version=playthrough.quest_version,
        ).first()
        if challenge is None:
            raise NotFound("Défi introuvable.")

        transcribed_text = None
        answer = serializer.validated_data["answer"]

        if challenge.input_type in ("handwriting_pad", "dictee"):
            image = request.FILES.get("image")
            if image is None:
                raise ValidationError("Une image manuscrite est requise.")
            try:
                result = recognize(
                    image.read(),
                    recognition_mode=challenge.recognition_mode,
                    expected_answer=challenge.expected_answer,
                )
            except VisionUnavailable as exc:
                return Response(
                    {"detail": str(exc), "code": "AI_UNAVAILABLE"},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )
            except HandwritingRecognitionError as exc:
                raise ValidationError(str(exc))
            transcribed_text = result["transcribed_text"]
            answer = transcribed_text

        is_correct = grade_answer(challenge, answer)

        previous_attempts = Attempt.objects.filter(
            playthrough=playthrough, challenge=challenge
        )
        retry_count = previous_attempts.count()
        points_awarded = challenge.points if is_correct else 0

        Attempt.objects.create(
            playthrough=playthrough,
            challenge=challenge,
            is_correct=is_correct,
            answered_value=answer,
            points_awarded=points_awarded,
            retry_count=retry_count,
        )

        if is_correct:
            playthrough.score += points_awarded
            playthrough.save(update_fields=["score"])

        return Response(
            {
                "is_correct": is_correct,
                "points_awarded": points_awarded,
                "score": playthrough.score,
                "transcribed_text": transcribed_text,
                "correct_answer": challenge.expected_answer if not is_correct else None,
                "feedback": (
                    "Bravo, bonne réponse ! 🎉"
                    if is_correct
                    else "Pas tout à fait, réessaie ! 💪"
                ),
            }
        )

    @staticmethod
    def _get_playthrough(playthrough_id):
        try:
            playthrough = Playthrough.objects.select_related(
                "quest", "quest_version"
            ).get(id=playthrough_id)
        except Playthrough.DoesNotExist:
            raise NotFound("Partie introuvable.")
        if playthrough.status == "completed":
            raise PermissionDenied("Cette partie est déjà terminée.")
        return playthrough


class PublicAttemptSkipView(APIView):
    """Public endpoint: skip a challenge that cannot be answered.

    Records the skip as an ``Attempt`` with ``skipped=True`` and zero points so
    it is tracked in the report without counting as a wrong answer, then lets
    the child move on instead of blocking the quest.
    """

    permission_classes = (AllowAny,)

    def post(self, request, playthrough_id):
        playthrough = PublicAttemptSubmitView._get_playthrough(playthrough_id)
        serializer = AttemptSkipSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        challenge = Challenge.objects.filter(
            id=serializer.validated_data["challenge_id"],
            quest_version=playthrough.quest_version,
        ).first()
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

    def post(self, request, playthrough_id):
        playthrough = PublicAttemptSubmitView._get_playthrough(playthrough_id)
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
