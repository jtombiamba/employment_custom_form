from rest_framework import permissions

from apps.forms.models import Form, FormVersion, Question


class IsFormOwner(permissions.BasePermission):
    """Only the form owner can perform the action."""

    def has_object_permission(self, request, view, obj):
        # Form is directly passed
        if isinstance(obj, Form):
            return obj.owner_id == request.user.id
        # FormVersion has a form FK
        if isinstance(obj, FormVersion):
            return obj.form.owner_id == request.user.id
        # Question has a version -> form FK
        if isinstance(obj, Question):
            return obj.form_version.form.owner_id == request.user.id
        return False


class IsVersionDraftOrOwner(permissions.BasePermission):
    """Only allow modifications to draft versions, and only by the owner."""

    def has_object_permission(self, request, view, obj):
        version = self._get_version(obj)
        if version is None:
            return False
        if version.form.owner_id != request.user.id:
            return False
        # Read permissions always allowed for owner
        if request.method in permissions.SAFE_METHODS:
            return True
        # Write only allowed on draft
        return version.status == "draft"

    @staticmethod
    def _get_version(obj):
        if isinstance(obj, FormVersion):
            return obj
        if isinstance(obj, Question):
            return obj.form_version
        return None
