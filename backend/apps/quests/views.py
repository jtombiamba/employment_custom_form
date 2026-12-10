from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from .models import Quest
from .permissions import IsQuestOwner
from .serializers import QuestCreateSerializer, QuestSerializer, QuestUpdateSerializer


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
