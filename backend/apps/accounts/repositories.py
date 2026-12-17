"""Persistence helpers for the user credit balance.

All credit-related SQL lives here so views and services stay free of raw
query logic. Queries are intentionally atomic to stay correct under concurrency.
"""

from django.db.models import F
from django.utils import timezone

from apps.accounts.models import DEFAULT_CREDITS, User


def spend_credit(user_id) -> bool:
    """Deduct one credit when the balance is positive.

    Returns ``True`` when a credit was consumed, ``False`` when the balance was
    already empty (or the user does not exist).
    """
    return bool(
        User.objects.filter(pk=user_id, credits__gt=0).update(credits=F("credits") - 1)
    )


def refund_credit(user_id) -> None:
    """Return one credit to the balance (e.g. after a failed AI call)."""
    User.objects.filter(pk=user_id).update(credits=F("credits") + 1)


def reset_credits(user) -> None:
    """Top up the balance back to the default amount and stamp the operation."""
    user.credits = DEFAULT_CREDITS
    user.last_topup_at = timezone.now()
    user.save(update_fields=["credits", "last_topup_at"])
