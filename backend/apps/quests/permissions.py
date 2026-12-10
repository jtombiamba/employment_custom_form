from rest_framework import permissions

from .models import Quest


class IsQuestOwner(permissions.BasePermission):
    """Only the quest owner can perform the action."""

    def has_object_permission(self, request, view, obj):
        if isinstance(obj, Quest):
            return obj.owner_id == request.user.id
        return False
