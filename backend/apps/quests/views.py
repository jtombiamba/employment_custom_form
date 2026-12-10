from django.db import models
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Challenge, Quest
from .permissions import IsDraftQuest, IsQuestOwner
from .serializers import (
    ChallengeReorderSerializer,
    ChallengeSerializer,
    ChallengeWriteSerializer,
    QuestCreateSerializer,
    QuestGenerateSerializer,
    QuestSerializer,
    QuestUpdateSerializer,
)
from .services.ai import generate_challenges


class QuestListCreateView(generics.ListCreateAPIView):
    permission_classes = (IsAuthenticated,)

    def get_serializer_class(self):
        if self.request.method == "POST":
            return QuestCreateSerializer
        return QuestSerializer

    def get_queryset(self):
        return Quest.objects.filter(owner_id=self.request.user.id, is_archived=False)


class QuestDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = (IsAuthenticated, IsQuestOwner)
    serializer_class = QuestSerializer
    lookup_field = "id"
    lookup_url_kwarg = "id"

    def get_queryset(self):
        return Quest.objects.filter(owner_id=self.request.user.id)

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return QuestUpdateSerializer
        return QuestSerializer

    def perform_destroy(self, instance):
        instance.is_archived = True
        instance.save()


class QuestPublishView(APIView):
    """Publish a quest: generate a PIN and synthesize narration audio."""

    permission_classes = (IsAuthenticated, IsQuestOwner)

    def post(self, request, id):
        quest = generics.get_object_or_404(Quest, id=id, owner_id=request.user.id)

        quest.status = "published"
        quest.published_at = timezone.now()
        quest.save(update_fields=["status", "published_at"])

        from .tasks import generate_quest_audio

        generate_quest_audio.delay(str(quest.id))

        return Response(QuestSerializer(quest).data, status=status.HTTP_200_OK)


class ChallengeListCreateView(generics.ListCreateAPIView):
    permission_classes = (IsAuthenticated, IsDraftQuest)

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ChallengeWriteSerializer
        return ChallengeSerializer

    def get_queryset(self):
        return Challenge.objects.filter(
            quest_id=self.kwargs["quest_id"],
            quest__owner_id=self.request.user.id,
        ).prefetch_related("options")

    def perform_create(self, serializer):
        quest = generics.get_object_or_404(
            Quest, id=self.kwargs["quest_id"], owner_id=self.request.user.id
        )
        if quest.status != "draft":
            raise PermissionDenied(
                "Seules les quêtes en brouillon peuvent être modifiées."
            )
        max_order = Challenge.objects.filter(quest=quest).aggregate(
            max_order=models.Max("order_index")
        )["max_order"]
        serializer.save(quest=quest, order_index=(max_order or 0) + 1)


class ChallengeDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = (IsAuthenticated, IsQuestOwner, IsDraftQuest)
    lookup_field = "id"
    lookup_url_kwarg = "challenge_id"

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return ChallengeWriteSerializer
        return ChallengeSerializer

    def get_queryset(self):
        return Challenge.objects.filter(
            quest_id=self.kwargs["quest_id"],
            quest__owner_id=self.request.user.id,
        ).prefetch_related("options")


class ChallengeReorderView(APIView):
    permission_classes = (IsAuthenticated, IsQuestOwner)

    def post(self, request, quest_id):
        quest = generics.get_object_or_404(Quest, id=quest_id, owner_id=request.user.id)
        if quest.status != "draft":
            raise PermissionDenied(
                "Seules les quêtes en brouillon peuvent être modifiées."
            )
        serializer = ChallengeReorderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        challenge_ids = serializer.validated_data["challenge_ids"]
        challenges = list(
            Challenge.objects.filter(quest=quest, id__in=challenge_ids).values_list(
                "id", flat=True
            )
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

        challenges = generate_challenges(
            grade=data["grade"],
            subject=data["subject"],
            topic=data.get("topic", ""),
            count=data["count"],
        )
        return Response({"challenges": challenges})
