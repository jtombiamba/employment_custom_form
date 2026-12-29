import uuid

from django.conf import settings
from django.db import transaction
from django.db.models import Count, Prefetch, QuerySet
from rest_framework import generics, serializers, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.selectors import get_active_children
from apps.accounts.services.credits import (
    InsufficientCreditsError,
    credit_cost_for_tokens,
    refund_credit,
    require_credit,
)
from apps.jobs.service import enqueue
from apps.jobs.tasks import run_due_jobs
from apps.metrics.metrics import (
    record_challenges_per_quest,
    record_quest_version_created,
)
from apps.quests.models import Challenge, ChallengeOption, Quest, QuestVersion
from apps.quests.pagination import QuestPagination
from apps.quests.permissions import IsDraftVersion, IsQuestOwner
from apps.quests.selectors import (
    challenges_with_tts_tokens,
    count_challenges,
    get_next_challenge_order,
    get_owned_playthrough,
    get_playthrough_attempts,
    get_playthrough_challenges,
    get_report_attempts,
    get_report_challenges,
    get_report_playthroughs,
    list_published_share_links,
)
from apps.quests.serializers import (
    ChallengeReorderSerializer,
    ChallengeSerializer,
    ChallengeWriteSerializer,
    QuestCreateSerializer,
    QuestGenerateSerializer,
    QuestPublishSerializer,
    QuestSerializer,
    QuestUpdateSerializer,
    QuestVersionSerializer,
)
from apps.quests.services.ai import generate_challenges
from apps.quests.services.billing import record_usage
from apps.quests.services.publish import publish_version
from apps.quests.services.report import (
    aggregate_challenges,
    aggregate_topics,
    build_playthrough_report,
    serialize_topics,
)
from apps.quests.services.usage_summary import build_usage_summary
from config.tracing import set_span_attribute


def _challenges_prefetch() -> Prefetch:
    """Prefetch a version's challenges (with options) annotated with tts tokens."""
    return Prefetch(
        "challenges",
        queryset=challenges_with_tts_tokens().prefetch_related("options"),
    )


class QuestListCreateView(generics.ListCreateAPIView):
    permission_classes = (IsAuthenticated,)
    pagination_class = QuestPagination

    def get_serializer_class(self) -> type[serializers.ModelSerializer]:
        if self.request.method == "POST":
            return QuestCreateSerializer
        return QuestSerializer

    def get_queryset(self) -> QuerySet[Quest]:
        return (
            Quest.objects.filter(owner_id=self.request.user.id, is_archived=False)
            .annotate(versions_count=Count("versions"))
            .prefetch_related(
                Prefetch(
                    "versions__challenges",
                    queryset=challenges_with_tts_tokens().prefetch_related("options"),
                )
            )
            .order_by("-created_at")
        )

    def perform_create(self, serializer: QuestCreateSerializer) -> None:
        require_credit(self.request.user.id)
        serializer.save()


class QuestDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = (IsAuthenticated, IsQuestOwner)
    serializer_class = QuestSerializer
    lookup_field = "id"
    lookup_url_kwarg = "id"

    def get_queryset(self) -> QuerySet[Quest]:
        return (
            Quest.objects.filter(owner_id=self.request.user.id)
            .annotate(versions_count=Count("versions"))
            .prefetch_related(
                Prefetch(
                    "versions__challenges",
                    queryset=challenges_with_tts_tokens().prefetch_related("options"),
                )
            )
        )

    def get_serializer_class(self) -> type[serializers.ModelSerializer]:
        if self.request.method in ("PUT", "PATCH"):
            return QuestUpdateSerializer
        return QuestSerializer

    def perform_destroy(self, instance: Quest) -> None:
        instance.is_archived = True
        instance.save()


class QuestReportView(APIView):
    """Aggregate parent-facing progress & mastery report for a quest."""

    permission_classes = (IsAuthenticated, IsQuestOwner)

    def get(self, request: Request, id: uuid.UUID) -> Response:
        quest = generics.get_object_or_404(Quest, id=id, owner_id=request.user.id)

        challenges = get_report_challenges(quest)
        attempts = get_report_attempts(quest)
        playthroughs = get_report_playthroughs(quest)

        completed = [p for p in playthroughs if p.status == "completed"]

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
                "topics": serialize_topics(aggregate_topics(attempts)),
                "challenges": aggregate_challenges(challenges, attempts),
                "playthroughs": [
                    {
                        "id": str(p.id),
                        "child_name": p.child_name,
                        "child_id": str(p.child_id) if p.child_id else None,
                        "status": p.status,
                        "score": p.score,
                        "completed_at": p.completed_at,
                    }
                    for p in playthroughs
                ],
            }
        )


class QuestShareLinksView(APIView):
    """List the per-child share links of the quest's latest published version."""

    permission_classes = (IsAuthenticated, IsQuestOwner)

    def get(self, request: Request, id: uuid.UUID) -> Response:
        quest = generics.get_object_or_404(Quest, id=id, owner_id=request.user.id)
        links = list_published_share_links(quest)
        return Response(
            {
                "share_links": [
                    {
                        "child_id": str(link.child_id),
                        "child_name": link.child.name,
                        "pin": link.pin,
                    }
                    for link in links
                ]
            }
        )


class PlaythroughReportView(APIView):
    """Personalized, per-recipient breakdown of a single child's playthrough."""

    permission_classes = (IsAuthenticated,)

    def get(
        self, request: Request, id: uuid.UUID, playthrough_id: uuid.UUID
    ) -> Response:
        playthrough = get_owned_playthrough(
            playthrough_id, quest_id=id, user_id=request.user.id
        )
        challenges = get_playthrough_challenges(playthrough)
        attempts = get_playthrough_attempts(playthrough)
        return Response(build_playthrough_report(playthrough, challenges, attempts))


class QuestVersionListView(generics.ListAPIView):
    permission_classes = (IsAuthenticated, IsQuestOwner)
    serializer_class = QuestVersionSerializer

    def get_queryset(self) -> QuerySet[QuestVersion]:
        return QuestVersion.objects.filter(
            quest_id=self.kwargs["quest_id"],
            quest__owner_id=self.request.user.id,
        ).prefetch_related(_challenges_prefetch())


class QuestVersionCreateView(APIView):
    """Create a new draft version by copying the latest published version."""

    permission_classes = (IsAuthenticated, IsQuestOwner)

    def post(self, request: Request, quest_id: uuid.UUID) -> Response:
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

        version = QuestVersion.objects.prefetch_related(_challenges_prefetch()).get(
            id=version.id
        )
        record_quest_version_created()
        return Response(
            QuestVersionSerializer(version).data, status=status.HTTP_201_CREATED
        )


class QuestVersionDetailView(generics.RetrieveAPIView):
    permission_classes = (IsAuthenticated, IsQuestOwner)
    serializer_class = QuestVersionSerializer
    lookup_field = "id"
    lookup_url_kwarg = "version_id"

    def get_queryset(self) -> QuerySet[QuestVersion]:
        return (
            QuestVersion.objects.filter(
                quest_id=self.kwargs["quest_id"],
                quest__owner_id=self.request.user.id,
            )
            .select_related("quest")
            .prefetch_related(_challenges_prefetch())
        )


class QuestVersionPublishView(APIView):
    """Publish a draft version, retiring the previously published one."""

    permission_classes = (IsAuthenticated, IsQuestOwner)

    def post(
        self, request: Request, quest_id: uuid.UUID, version_id: uuid.UUID
    ) -> Response:
        version = generics.get_object_or_404(
            QuestVersion.objects.select_related("quest").prefetch_related(
                _challenges_prefetch()
            ),
            id=version_id,
            quest_id=quest_id,
            quest__owner_id=request.user.id,
        )

        if version.status != "draft":
            raise PermissionDenied("Seule une version en brouillon peut être publiée.")

        serializer = QuestPublishSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        child_ids = serializer.validated_data["child_ids"]

        children_by_id = {
            child.id: child for child in get_active_children(request.user.id, child_ids)
        }
        if len(children_by_id) != len(set(child_ids)):
            raise ValidationError("Certains enfants sont introuvables.")
        children = [children_by_id[cid] for cid in child_ids]

        with transaction.atomic():
            links = publish_version(version=version, children=children)

            # Fan out one durable job per challenge so each challenge's audio
            # is synthesized and stored independently (and retried in isolation).
            for challenge in version.challenges.all():
                enqueue(
                    "quests.generate_challenge_audio",
                    {"challenge_id": str(challenge.id)},
                    max_attempts=10,
                )

        record_challenges_per_quest(len(version.challenges.all()))

        transaction.on_commit(lambda: run_due_jobs.delay())

        return Response(
            {
                **QuestVersionSerializer(version).data,
                "share_links": [
                    {
                        "child_id": str(link.child_id),
                        "child_name": link.child.name,
                        "pin": link.pin,
                    }
                    for link in links
                ],
            },
            status=status.HTTP_200_OK,
        )


class ChallengeListCreateView(generics.ListCreateAPIView):
    permission_classes = (IsAuthenticated, IsQuestOwner, IsDraftVersion)

    def get_serializer_class(self) -> type[serializers.ModelSerializer]:
        if self.request.method == "POST":
            return ChallengeWriteSerializer
        return ChallengeSerializer

    def get_queryset(self) -> QuerySet[Challenge]:
        return (
            challenges_with_tts_tokens()
            .filter(
                quest_version_id=self.kwargs["version_id"],
                quest_version__quest_id=self.kwargs["quest_id"],
                quest_version__quest__owner_id=self.request.user.id,
            )
            .prefetch_related("options")
        )

    def perform_create(self, serializer: ChallengeWriteSerializer) -> None:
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
        if count_challenges(version) >= settings.QUESTS_MAX_CHALLENGES:
            raise ValidationError(
                f"Nombre maximum de défis atteint ({settings.QUESTS_MAX_CHALLENGES})."
            )
        serializer.save(
            quest_version=version, order_index=get_next_challenge_order(version)
        )


class ChallengeDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = (IsAuthenticated, IsQuestOwner, IsDraftVersion)
    lookup_field = "id"
    lookup_url_kwarg = "challenge_id"

    def get_serializer_class(self) -> type[serializers.ModelSerializer]:
        if self.request.method in ("PUT", "PATCH"):
            return ChallengeWriteSerializer
        return ChallengeSerializer

    def get_queryset(self) -> QuerySet[Challenge]:
        return (
            challenges_with_tts_tokens()
            .filter(
                quest_version_id=self.kwargs["version_id"],
                quest_version__quest_id=self.kwargs["quest_id"],
                quest_version__quest__owner_id=self.request.user.id,
            )
            .select_related("quest_version__quest")
            .prefetch_related("options")
        )


class ChallengeReorderView(APIView):
    permission_classes = (IsAuthenticated, IsQuestOwner)

    def post(
        self, request: Request, quest_id: uuid.UUID, version_id: uuid.UUID
    ) -> Response:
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


class UsageSummaryView(APIView):
    """Return the caller's per-capability AI usage and credits spent."""

    permission_classes = (IsAuthenticated,)

    def get(self, request: Request) -> Response:
        return Response(build_usage_summary(request.user.id))


class QuestGenerateView(APIView):
    """Generate a list of challenges via AI (mock by default)."""

    permission_classes = (IsAuthenticated,)

    def post(self, request: Request) -> Response:
        serializer = QuestGenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        set_span_attribute("api.endpoint", "quest.generate")
        set_span_attribute("api.grade", data["grade"])
        set_span_attribute("api.subject", data["subject"])
        set_span_attribute("api.count", data["count"])

        require_credit(request.user.id)
        try:
            result = generate_challenges(
                grade=data["grade"],
                subject=data["subject"],
                topic=data.get("topic", ""),
                count=data["count"],
            )
        except Exception:
            refund_credit(request.user.id)
            raise

        cost = credit_cost_for_tokens(result.usage.total_tokens)
        if cost > 1:
            try:
                require_credit(request.user.id, amount=cost - 1)
            except InsufficientCreditsError:
                refund_credit(request.user.id)
                raise

        record_usage(
            challenge=None,
            capability="text",
            provider=result.provider,
            usage=result.usage,
            owner_id=request.user.id,
        )

        return Response(
            {
                "challenges": result.challenges,
                "usage": {
                    "prompt_tokens": result.usage.prompt_tokens,
                    "completion_tokens": result.usage.completion_tokens,
                    "total_tokens": result.usage.total_tokens,
                },
                "cost": cost,
            }
        )
