import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db

User = get_user_model()


@pytest.fixture
def user():
    return User.objects.create_user(
        email="owner@example.com", password="pass12345", first_name="Jane"
    )


@pytest.fixture
def api_client():
    return APIClient()


def test_login_sets_http_only_cookie(api_client, user):
    resp = api_client.post(
        reverse("auth-login"),
        {"email": "owner@example.com", "password": "pass12345"},
        format="json",
    )

    assert resp.status_code == 200
    assert "refresh" in resp.data

    cookie = resp.cookies[settings.AUTH_COOKIE_NAME]
    assert cookie.value == resp.data["refresh"]
    assert cookie["httponly"] is True
    assert cookie["samesite"] == "Lax"


def test_session_returns_access_and_user_with_cookie(api_client, user):
    refresh = _login_and_get_refresh(api_client, user)

    client = APIClient()
    client.cookies[settings.AUTH_COOKIE_NAME] = refresh
    resp = client.get(reverse("auth-session"))

    assert resp.status_code == 200
    assert resp.data["access"]
    assert resp.data["user"]["email"] == "owner@example.com"
    assert resp.data["user"]["first_name"] == "Jane"


def test_session_without_cookie_returns_401(api_client):
    resp = api_client.get(reverse("auth-session"))
    assert resp.status_code == 401


def test_session_with_invalid_cookie_returns_401(api_client):
    client = APIClient()
    client.cookies[settings.AUTH_COOKIE_NAME] = "not-a-real-token"
    resp = client.get(reverse("auth-session"))
    assert resp.status_code == 401


def test_logout_clears_cookie(api_client, user):
    refresh = _login_and_get_refresh(api_client, user)

    client = APIClient()
    client.cookies[settings.AUTH_COOKIE_NAME] = refresh
    resp = client.post(reverse("auth-logout"), {}, format="json")

    assert resp.status_code == 200
    cookie = resp.cookies[settings.AUTH_COOKIE_NAME]
    assert cookie["max-age"] == 0


def _login_and_get_refresh(client, user):
    resp = client.post(
        reverse("auth-login"),
        {"email": "owner@example.com", "password": "pass12345"},
        format="json",
    )
    return resp.data["refresh"]
