import pytest
from django.utils import timezone
from rest_framework.exceptions import NotFound

from apps.accounts.models import Child
from apps.quests.models import Quest, QuestShareLink, QuestVersion
from apps.quests.repositories import create_share_link, revoke_share_links
from apps.quests.selectors import get_share_link


@pytest.fixture
def published_version(user):
    quest = Quest.objects.create(owner=user, title="Partage", target_grade="CE1")
    return QuestVersion.objects.create(
        quest=quest, status="published", published_at=timezone.now()
    )


@pytest.fixture
def child(user):
    return Child.objects.create(parent=user, name="Léa")


@pytest.mark.django_db
class TestShareLinkRepository:
    def test_create_and_lookup_share_link(self, published_version, child):
        link = create_share_link(
            quest_version=published_version, child=child, pin="123456"
        )

        found = get_share_link("123456")
        assert found.id == link.id
        assert found.child_id == child.id
        assert found.quest_version_id == published_version.id

    def test_revoke_share_links(self, published_version, child):
        create_share_link(quest_version=published_version, child=child, pin="111111")
        create_share_link(quest_version=published_version, child=child, pin="222222")

        assert revoke_share_links(published_version) == 2
        assert (
            QuestShareLink.objects.filter(quest_version=published_version).count() == 0
        )


@pytest.mark.django_db
class TestShareLinkSelector:
    def test_unknown_pin_returns_404(self):
        with pytest.raises(NotFound):
            get_share_link("000000")

    def test_inactive_child_link_is_revoked(self, published_version, child):
        create_share_link(quest_version=published_version, child=child, pin="333333")
        child.is_active = False
        child.save(update_fields=["is_active"])

        with pytest.raises(NotFound):
            get_share_link("333333")

    def test_draft_version_link_is_not_served(self, user, child):
        quest = Quest.objects.create(owner=user, title="Brouillon")
        version = QuestVersion.objects.create(quest=quest, status="draft")
        create_share_link(quest_version=version, child=child, pin="444444")

        with pytest.raises(NotFound):
            get_share_link("444444")
