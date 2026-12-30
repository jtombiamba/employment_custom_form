import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from apps.accounts.models import Child

pytestmark = pytest.mark.django_db

User = get_user_model()


@pytest.fixture
def user():
    return User.objects.create_user(email="owner@example.com", password="pass12345")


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


class TestChildCRUD:
    def test_create_child(self, auth_client):
        resp = auth_client.post("/api/auth/children/", {"name": "Léa"}, format="json")
        assert resp.status_code == 201
        assert resp.data["name"] == "Léa"
        assert Child.objects.count() == 1

    def test_create_child_trims_and_requires_name(self, auth_client):
        resp = auth_client.post("/api/auth/children/", {"name": "   "}, format="json")
        assert resp.status_code == 400

    def test_list_children(self, auth_client, user):
        Child.objects.create(parent=user, name="Léa")
        Child.objects.create(parent=user, name="Tom")
        resp = auth_client.get("/api/auth/children/")
        assert resp.status_code == 200
        assert [c["name"] for c in resp.data] == ["Léa", "Tom"]

    def test_rename_child(self, auth_client, user):
        child = Child.objects.create(parent=user, name="Léa")
        resp = auth_client.patch(
            f"/api/auth/children/{child.id}/", {"name": "Léa-Marie"}, format="json"
        )
        assert resp.status_code == 200
        child.refresh_from_db()
        assert child.name == "Léa-Marie"

    def test_soft_delete_child(self, auth_client, user):
        child = Child.objects.create(parent=user, name="Léa")
        resp = auth_client.delete(f"/api/auth/children/{child.id}/")
        assert resp.status_code == 204
        child.refresh_from_db()
        assert child.is_active is False
        assert auth_client.get("/api/auth/children/").data == []

    def test_cannot_see_other_parent_children(self, other_client, user):
        Child.objects.create(parent=user, name="Léa")
        assert other_client.get("/api/auth/children/").data == []

    def test_cannot_delete_other_parent_child(self, other_client, user):
        child = Child.objects.create(parent=user, name="Léa")
        resp = other_client.delete(f"/api/auth/children/{child.id}/")
        assert resp.status_code == 404
        child.refresh_from_db()
        assert child.is_active is True
