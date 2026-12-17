from django.db import models, transaction
from django.db.models import Count
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.services.credits import refund_credit, require_credit
from apps.jobs.service import enqueue
from apps.jobs.tasks import run_due_jobs
from apps.quests.models import Attempt, Challenge, ChallengeOption, Quest, QuestVersion
from apps.quests.permissions import IsDraftVersion, IsQuestOwner
from apps.quests.serializers import (
    ChallengeReorderSerializer,
    ChallengeSerializer,
    ChallengeWriteSerializer,
    QuestCreateSerializer,
    QuestGenerateSerializer,
    QuestSerializer,
    QuestUpdateSerializer,
    QuestVersionSerializer,
)
from apps.quests.services.ai import generate_challenges


class QuestListCreateView(generics.ListCreateAPIView):
    permission_classes = (IsAuthenticated,)

    def get_serializer_class(self):
        if self.request.method == "POST":
            return QuestCreateSerializer
        return QuestSerializer

    def get_queryset(self):
        return (
            Quest.objects.filter(owner_id=self.request.user.id, is_archived=False)
            .annotate(versions_count=Count("versions"))
            .prefetch_related("versions__challenges__options")
        )

    def perform_create(self, serializer):
        require_credit(self.request.user.id)
        serializer.save()


class QuestDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = (IsAuthenticated, IsQuestOwner)
    serializer_class = QuestSerializer
    lookup_field = "id"
    lookup_url_kwarg = "id"

    def get_queryset(self):
        return (
            Quest.objects.filter(owner_id=self.request.user.id)
            .annotate(versions_count=Count("versions"))
            .prefetch_related("versions__challenges__options")
        )

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return QuestUpdateSerializer
        return QuestSerializer

    def perform_destroy(self, instance):
        instance.is_archived = True
        instance.save()


class QuestReportView(APIView):
    """Aggregate parent-facing progress & mastery report for a quest."""

    permission_classes = (IsAuthenticated, IsQuestOwner)

    def get(self, request, id):
        quest = generics.get_object_or_404(Quest, id=id, owner_id=request.user.id)

        published = (
            quest.versions.filter(status="published")
            .order_by("-version_number")
            .first()
        )
        challenges = list(published.challenges.all()) if published else []
        attempts = list(
            Attempt.objects.filter(
                challenge__quest_version__quest=quest
            ).select_related("challenge")
        )
        playthroughs = list(quest.playthroughs.all())

        completed = [p for p in playthroughs if p.status == "completed"]

        # Per-topic aggregation
        topic_stats = {}
        for attempt in attempts:
            topic = attempt.challenge.topic or "sans thème"
            stats = topic_stats.setdefault(
                topic, {"attempts": 0, "correct": 0, "retries": 0, "skipped": 0}
            )
            stats["attempts"] += 1
            if attempt.skipped:
                stats["skipped"] += 1
            elif attempt.is_correct:
                stats["correct"] += 1
            else:
                stats["retries"] += 1

        # Per-challenge aggregation
        challenge_stats = []
        for challenge in challenges:
            challenge_attempts = [a for a in attempts if a.challenge_id == challenge.id]
            correct = sum(1 for a in challenge_attempts if a.is_correct)
            skipped = sum(1 for a in challenge_attempts if a.skipped)
            challenge_stats.append(
                {
                    "id": str(challenge.id),
                    "display_text": challenge.display_text,
                    "topic": challenge.topic,
                    "input_type": challenge.input_type,
                    "attempts": len(challenge_attempts),
                    "correct": correct,
                    "retries": len(challenge_attempts) - correct - skipped,
                    "skipped": skipped,
                }
            )

        total_points = sum(c.points for c in challenges)
        average_score = (
            round(sum(p.score for p in completed) / len(completed)) if completed else 0
        )

        return Response(
            {
                "quest": {
                    "id": str(quest.id),
                    "title": quest.title,
                    "target_grade": quest.target_grade,
                },
                "playthrough_count": len(playthroughs),
                "completed_count": len(completed),
                "average_score": average_score,
                "total_points": total_points,
                "topics": [
                    {
                        "topic": topic,
                        "attempts": stats["attempts"],
                        "correct": stats["correct"],
                        "retries": stats["retries"],
                        "skipped": stats["skipped"],
                        "accuracy": (
                            round(
                                stats["correct"]
                                / (stats["attempts"] - stats["skipped"]),
                                2,
                            )
                            if (stats["attempts"] - stats["skipped"])
                            else 0
                        ),
                    }
                    for topic, stats in topic_stats.items()
                ],
                "challenges": challenge_stats,
            }
        )


class QuestVersionListView(generics.ListAPIView):
    permission_classes = (IsAuthenticated, IsQuestOwner)
    serializer_class = QuestVersionSerializer

    def get_queryset(self):
        return QuestVersion.objects.filter(
            quest_id=self.kwargs["quest_id"],
            quest__owner_id=self.request.user.id,
        ).prefetch_related("challenges__options")


class QuestVersionCreateView(APIView):
    """Create a new draft version by copying the latest published version."""

    permission_classes = (IsAuthenticated, IsQuestOwner)

    def post(self, request, quest_id):
        quest = generics.get_object_or_404(Quest, id=quest_id, owner_id=request.user.id)

        source = (
            quest.versions.filter(status="published")
            .order_by("-version_number")
            .first()
            or quest.versions.order_by("-version_number").first()
        )

        with transaction.atomic():
            version = QuestVersion.objects.create(quest=quest)
            if source:
                for challenge in source.challenges.all().prefetch_related("options"):
                    copy = Challenge.objects.create(
                        quest_version=version,
                        order_index=challenge.order_index,
                        subject=challenge.subject,
                        topic=challenge.topic,
                        input_type=challenge.input_type,
                        display_text=challenge.display_text,
                        spoken_text=challenge.spoken_text,
                        audio_url="",
                        hint_text=challenge.hint_text,
                        hint_audio_url="",
                        show_letter_boxes=challenge.show_letter_boxes,
                        expected_answer=challenge.expected_answer,
                        accepted_aliases=list(challenge.accepted_aliases),
                        recognition_mode=challenge.recognition_mode,
                        points=challenge.points,
                    )
                    for option in challenge.options.all():
                        ChallengeOption.objects.create(
                            challenge=copy,
                            order_index=option.order_index,
                            label=option.label,
                            value=option.value,
                            icon=option.icon,
                        )

        version = QuestVersion.objects.prefetch_related("challenges__options").get(
            id=version.id
        )
        return Response(
            QuestVersionSerializer(version).data, status=status.HTTP_201_CREATED
        )


class QuestVersionDetailView(generics.RetrieveAPIView):
    permission_classes = (IsAuthenticated, IsQuestOwner)
    serializer_class = QuestVersionSerializer
    lookup_field = "id"
    lookup_url_kwarg = "version_id"

    def get_queryset(self):
        return (
            QuestVersion.objects.filter(
                quest_id=self.kwargs["quest_id"],
                quest__owner_id=self.request.user.id,
            )
            .select_related("quest")
            .prefetch_related("challenges__options")
        )


class QuestVersionPublishView(APIView):
    """Publish a draft version, retiring the previously published one."""

    permission_classes = (IsAuthenticated, IsQuestOwner)

    def post(self, request, quest_id, version_id):
        version = generics.get_object_or_404(
            QuestVersion.objects.select_related("quest").prefetch_related(
                "challenges__options"
            ),
            id=version_id,
            quest_id=quest_id,
            quest__owner_id=request.user.id,
        )

        if version.status != "draft":
            raise PermissionDenied("Seule une version en brouillon peut être publiée.")

        with transaction.atomic():
            QuestVersion.objects.filter(quest_id=quest_id, status="published").update(
                status="archived"
            )

            version.status = "published"
            version.published_at = timezone.now()
            version.share_pin = QuestVersion._generate_unique_pin()
            version.save(update_fields=["status", "published_at", "share_pin"])

            quest = version.quest
            quest.status = "published"
            quest.published_at = version.published_at
            quest.save(update_fields=["status", "published_at"])

            # Fan out one durable job per challenge so each challenge's audio
            # is synthesized and stored independently (and retried in isolation).
            for challenge in version.challenges.all():
                enqueue(
                    "quests.generate_challenge_audio",
                    {"challenge_id": str(challenge.id)},
                )

        transaction.on_commit(lambda: run_due_jobs.delay())

        return Response(QuestVersionSerializer(version).data, status=status.HTTP_200_OK)


class ChallengeListCreateView(generics.ListCreateAPIView):
    permission_classes = (IsAuthenticated, IsQuestOwner, IsDraftVersion)

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ChallengeWriteSerializer
        return ChallengeSerializer

    def get_queryset(self):
        return Challenge.objects.filter(
            quest_version_id=self.kwargs["version_id"],
            quest_version__quest_id=self.kwargs["quest_id"],
            quest_version__quest__owner_id=self.request.user.id,
        ).prefetch_related("options")

    def perform_create(self, serializer):
        version = generics.get_object_or_404(
            QuestVersion,
            id=self.kwargs["version_id"],
            quest_id=self.kwargs["quest_id"],
            quest__owner_id=self.request.user.id,
        )
        if version.status != "draft":
            raise PermissionDenied(
                "Seules les versions en brouillon peuvent être modifiées."
            )
        max_order = Challenge.objects.filter(quest_version=version).aggregate(
            max_order=models.Max("order_index")
        )["max_order"]
        serializer.save(quest_version=version, order_index=(max_order or 0) + 1)


class ChallengeDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = (IsAuthenticated, IsQuestOwner, IsDraftVersion)
    lookup_field = "id"
    lookup_url_kwarg = "challenge_id"

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return ChallengeWriteSerializer
        return ChallengeSerializer

    def get_queryset(self):
        return (
            Challenge.objects.filter(
                quest_version_id=self.kwargs["version_id"],
                quest_version__quest_id=self.kwargs["quest_id"],
                quest_version__quest__owner_id=self.request.user.id,
            )
            .select_related("quest_version__quest")
            .prefetch_related("options")
        )


class ChallengeReorderView(APIView):
    permission_classes = (IsAuthenticated, IsQuestOwner)

    def post(self, request, quest_id, version_id):
        version = generics.get_object_or_404(
            QuestVersion,
            id=version_id,
            quest_id=quest_id,
            quest__owner_id=request.user.id,
        )
        if version.status != "draft":
            raise PermissionDenied(
                "Seules les versions en brouillon peuvent être modifiées."
            )
        serializer = ChallengeReorderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        challenge_ids = serializer.validated_data["challenge_ids"]
        challenges = list(
            Challenge.objects.filter(
                quest_version=version, id__in=challenge_ids
            ).values_list("id", flat=True)
        )
        if set(challenges) != set(challenge_ids):
            raise ValidationError("Certains défis sont invalides ou manquants.")

        for idx, c_id in enumerate(challenge_ids):
            Challenge.objects.filter(id=c_id).update(order_index=idx)

        return Response({"message": "Défis réordonnés"})


class QuestGenerateView(APIView):
    """Generate a list of challenges via AI (mock by default)."""

    permission_classes = (IsAuthenticated,)

    def post(self, request):
        serializer = QuestGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        require_credit(request.user.id)
        try:
            challenges = generate_challenges(
                grade=data["grade"],
                subject=data["subject"],
                topic=data.get("topic", ""),
                count=data["count"],
            )
        except Exception:
            refund_credit(request.user.id)
            raise
        return Response({"challenges": challenges})
