"""Business rules for the user credit balance.

Keeps pricing and the top-up cooldown in one place while delegating database
access to :mod:`apps.accounts.repositories` (SOLID: services orchestrate,
repositories query).
"""

from datetime import timedelta
from math import ceil

from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import APIException

from apps.accounts import repositories
from apps.metrics.metrics import record_topup_created

CREDIT_COST_QUEST = 1
CREDIT_COST_GENERATE = 1
CREDIT_COST_RECOGNITION = 1

TOKENS_PER_CREDIT = 500

TOPUP_COOLDOWN = timedelta(hours=24)


class InsufficientCreditsError(APIException):
    status_code = status.HTTP_402_PAYMENT_REQUIRED
    default_detail = "Crédits insuffisants. Rechargez pour continuer."
    default_code = "NO_CREDITS"


class TopupCooldownError(APIException):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = "Recharge déjà effectuée récemment. Réessayez plus tard."
    default_code = "TOPUP_COOLDOWN"

    def __init__(self, retry_after, detail=None, code=None):
        super().__init__(detail or self.default_detail, code)
        self.retry_after = retry_after


def credit_cost_for_tokens(total_tokens: int) -> int:
    """Return the credit price for a token amount (minimum 1 credit)."""
    return max(1, ceil(total_tokens / TOKENS_PER_CREDIT))


def require_credit(user_id, amount: int = 1) -> None:
    """Consume ``amount`` credits, raising :class:`InsufficientCreditsError` if empty."""
    if not repositories.spend_credits(user_id, amount):
        raise InsufficientCreditsError()


def refund_credit(user_id, amount: int = 1) -> None:
    """Return ``amount`` credits (used when a paid-for operation failed)."""
    repositories.refund_credits(user_id, amount)


def topup(user) -> None:
    """Reset the balance to the default amount, enforcing a 24h cooldown."""
    retry_after = _topup_retry_after(user)
    if retry_after > 0:
        raise TopupCooldownError(retry_after)
    repositories.reset_credits(user)
    record_topup_created()


def _topup_retry_after(user) -> int:
    if user.last_topup_at is None:
        return 0
    remaining = TOPUP_COOLDOWN - (timezone.now() - user.last_topup_at)
    return max(0, int(remaining.total_seconds()))
