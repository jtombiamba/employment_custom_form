"""Read-only query helpers for children profiles."""

from apps.accounts.models import Child


def list_active_children(parent_id) -> list[Child]:
    """Return the active children of ``parent_id`` in creation order."""
    return list(Child.objects.filter(parent_id=parent_id, is_active=True))


def get_active_children(parent_id, child_ids) -> list[Child]:
    """Return the active children of ``parent_id`` matching ``child_ids``."""
    return list(
        Child.objects.filter(parent_id=parent_id, is_active=True, id__in=child_ids)
    )
