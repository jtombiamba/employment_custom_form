"""Persistence helpers for the user credit balance.

All credit-related SQL lives here so views and services stay free of raw
query logic. Queries are intentionally atomic to stay correct under concurrency.
"""

from django.db.models import F
from django.utils import timezone

from apps.accounts.models import DEFAULT_CREDITS, User


def spend_credits(user_id, amount: int = 1) -> bool:
    """Deduct ``amount`` credits when the balance is sufficient.

    Returns ``True`` when the credits were consumed, ``False`` when the balance
    was too low (or the user does not exist).
    """
    return bool(
        User.objects.filter(pk=user_id, credits__gte=amount).update(
            credits=F("credits") - amount
        )
    )


def refund_credits(user_id, amount: int = 1) -> None:
    """Return ``amount`` credits to the balance (e.g. after a failed AI call)."""
    User.objects.filter(pk=user_id).update(credits=F("credits") + amount)


def reset_credits(user) -> None:
    """Top up the balance back to the default amount and stamp the operation."""
    user.credits = DEFAULT_CREDITS
    user.last_topup_at = timezone.now()
    user.save(update_fields=["credits", "last_topup_at"])
