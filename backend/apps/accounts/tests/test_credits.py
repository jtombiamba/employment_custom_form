from datetime import timedelta

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts import repositories
from apps.accounts.models import DEFAULT_CREDITS
from apps.accounts.services.credits import (
    InsufficientCreditsError,
    TopupCooldownError,
    require_credit,
    topup,
)

pytestmark = pytest.mark.django_db

User = get_user_model()


@pytest.fixture
def user():
    return User.objects.create_user(email="owner@example.com", password="pass12345")


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def auth_client(user):
    client = APIClient()
    client.force_authenticate(user=user)
    return client


class TestCreditRepository:
    def test_spend_credit_deducts(self, user):
        assert repositories.spend_credit(user.id) is True
        user.refresh_from_db()
        assert user.credits == DEFAULT_CREDITS - 1

    def test_spend_credit_blocks_when_empty(self, user):
        user.credits = 0
        user.save(update_fields=["credits"])
        assert repositories.spend_credit(user.id) is False

    def test_refund_credit(self, user):
        user.credits = 3
        user.save(update_fields=["credits"])
        repositories.refund_credit(user.id)
        user.refresh_from_db()
        assert user.credits == 4


class TestCreditService:
    def test_require_credit_raises_when_empty(self, user):
        user.credits = 0
        user.save(update_fields=["credits"])
        with pytest.raises(InsufficientCreditsError):
            require_credit(user.id)

    def test_topup_resets_to_default_and_stamps(self, user):
        user.credits = 5
        user.save(update_fields=["credits"])
        topup(user)
        user.refresh_from_db()
        assert user.credits == DEFAULT_CREDITS
        assert user.last_topup_at is not None

    def test_topup_enforces_24h_cooldown(self, user):
        user.last_topup_at = timezone.now() - timedelta(hours=1)
        user.save(update_fields=["last_topup_at"])
        with pytest.raises(TopupCooldownError) as exc:
            topup(user)
        assert exc.value.retry_after > 0

    def test_topup_allowed_after_cooldown(self, user):
        user.credits = 2
        user.last_topup_at = timezone.now() - timedelta(hours=25)
        user.save(update_fields=["credits", "last_topup_at"])
        topup(user)
        user.refresh_from_db()
        assert user.credits == DEFAULT_CREDITS


class TestTopupView:
    def test_topup_resets_credits(self, auth_client, user):
        user.credits = 3
        user.save(update_fields=["credits"])
        resp = auth_client.post("/api/auth/topup/", format="json")
        assert resp.status_code == 200
        assert resp.data["credits"] == DEFAULT_CREDITS

    def test_topup_second_call_within_cooldown_returns_429(self, auth_client):
        auth_client.post("/api/auth/topup/", format="json")
        resp = auth_client.post("/api/auth/topup/", format="json")
        assert resp.status_code == 429
        assert resp.data["code"] == "TOPUP_COOLDOWN"
        assert resp.data["retry_after"] > 0

    def test_topup_requires_auth(self, api_client):
        assert api_client.post("/api/auth/topup/", format="json").status_code == 401


class TestMeView:
    def test_me_exposes_credits(self, auth_client, user):
        resp = auth_client.get("/api/auth/me/")
        assert resp.status_code == 200
        assert resp.data["credits"] == DEFAULT_CREDITS
