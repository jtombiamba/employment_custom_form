import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

User = get_user_model()


@pytest.fixture
def user():
    return User.objects.create_user(
        email="owner@example.com", password="pass12345"
    )


@pytest.fixture
def other_user():
    return User.objects.create_user(
        email="other@example.com", password="pass12345"
    )


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def auth_client(api_client, user):
    api_client.force_authenticate(user=user)
    return api_client


@pytest.fixture
def other_client(api_client, other_user):
    api_client.force_authenticate(user=other_user)
    return api_client


@pytest.fixture
def form(user):
    from apps.forms.models import Form

    return Form.objects.create(owner=user, title="Test Form", description="A form")


@pytest.fixture
def version(form):
    from apps.forms.models import FormVersion

    return FormVersion.objects.create(form=form)
