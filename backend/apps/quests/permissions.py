from typing import Any

from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.quests.models import Challenge, ChallengeOption, Quest, QuestVersion


class IsQuestOwner(permissions.BasePermission):
    """Only the quest owner can perform the action."""

    def has_object_permission(self, request: Request, view: APIView, obj: Any) -> bool:
        if isinstance(obj, Quest):
            return obj.owner_id == request.user.id
        if isinstance(obj, QuestVersion):
            return obj.quest.owner_id == request.user.id
        if isinstance(obj, Challenge):
            return obj.quest_version.quest.owner_id == request.user.id
        if isinstance(obj, ChallengeOption):
            return obj.challenge.quest_version.quest.owner_id == request.user.id
        return False


class IsDraftVersion(permissions.BasePermission):
    """Only allow modifications while the version is still a draft."""

    def has_object_permission(self, request: Request, view: APIView, obj: Any) -> bool:
        version = None
        if isinstance(obj, QuestVersion):
            version = obj
        elif isinstance(obj, Challenge):
            version = obj.quest_version
        if version is None:
            return False
        if version.quest.owner_id != request.user.id:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return version.status == "draft"
