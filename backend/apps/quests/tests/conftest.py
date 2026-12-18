import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.accounts.models import Child
from apps.quests.models import QuestShareLink

User = get_user_model()


def make_share_link(version, pin, name="Enfant", child=None):
    """Create a child + per-child share link for ``version`` and return the pin."""
    if child is None:
        child = Child.objects.create(parent=version.quest.owner, name=name)
    QuestShareLink.objects.create(quest_version=version, child=child, pin=pin)
    return pin


@pytest.fixture
def user():
    return User.objects.create_user(email="parent@example.com", password="pass12345")


@pytest.fixture
def other_user():
    return User.objects.create_user(email="other@example.com", password="pass12345")


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def auth_client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.fixture
def other_client(other_user):
    client = APIClient()
    client.force_authenticate(user=other_user)
    return client
