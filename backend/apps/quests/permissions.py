from rest_framework import permissions

from .models import Challenge, ChallengeOption, Quest


class IsQuestOwner(permissions.BasePermission):
    """Only the quest owner can perform the action."""

    def has_object_permission(self, request, view, obj):
        if isinstance(obj, Quest):
            return obj.owner_id == request.user.id
        if isinstance(obj, Challenge):
            return obj.quest.owner_id == request.user.id
        if isinstance(obj, ChallengeOption):
            return obj.challenge.quest.owner_id == request.user.id
        return False


class IsDraftQuest(permissions.BasePermission):
    """Only allow modifications when the quest is still a draft."""

    def has_object_permission(self, request, view, obj):
        quest = None
        if isinstance(obj, Quest):
            quest = obj
        elif isinstance(obj, Challenge):
            quest = obj.quest
        if quest is None:
            return False
        if quest.owner_id != request.user.id:
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return quest.status == "draft"
