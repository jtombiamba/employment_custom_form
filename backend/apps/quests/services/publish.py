"""Publishing a quest version: archive old, mint per-child share links.

The service orchestrates the write side of publishing without touching the
ORM directly; all persistence goes through :mod:`apps.quests.repositories`.
"""

from django.utils import timezone

from apps.accounts.models import Child
from apps.quests.models import QuestShareLink, QuestVersion
from apps.quests.repositories import (
    archive_published_versions,
    create_share_link,
    mark_quest_published,
    mark_version_published,
    revoke_quest_share_links,
)


def publish_version(
    *, version: QuestVersion, children: list[Child]
) -> list[QuestShareLink]:
    """Publish ``version`` and mint one share link per child.

    Archives any previously published version, stamps the publication time,
    revokes all existing share links for the quest, then creates a fresh link
    for each selected child. The in-memory ``version`` is updated so callers
    can serialize it without an extra reload.
    """
    published_at = timezone.now()

    archive_published_versions(version.quest_id)
    mark_version_published(version.id, published_at)
    mark_quest_published(version.quest_id, published_at)
    revoke_quest_share_links(version.quest_id)

    version.status = "published"
    version.published_at = published_at

    return [create_share_link(quest_version=version, child=child) for child in children]
