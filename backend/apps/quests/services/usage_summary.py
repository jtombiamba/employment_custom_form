"""Build a parent-facing summary of their AI usage (credits + tokens).

Orchestration only: data access goes through :mod:`apps.quests.selectors` and
credit pricing through :mod:`apps.accounts.services.credits`.
"""

from apps.accounts.services.credits import credit_cost_for_tokens
from apps.quests import selectors
from apps.quests.models import TokenUsage

RECENT_LIMIT = 20


def build_usage_summary(owner_id, recent_limit: int = RECENT_LIMIT) -> dict:
    """Return per-capability totals, total credits spent and recent usage."""
    rows = selectors.get_owner_usage_rows(owner_id)
    totals: dict[str, dict] = {}
    credits_spent = 0
    for row in rows:
        cost = credit_cost_for_tokens(row.total_tokens)
        credits_spent += cost
        entry = totals.setdefault(
            row.capability, {"calls": 0, "total_tokens": 0, "credits": 0}
        )
        entry["calls"] += 1
        entry["total_tokens"] += row.total_tokens
        entry["credits"] += cost

    return {
        "totals": totals,
        "credits_spent": credits_spent,
        "recent": [_serialize_row(row) for row in rows[:recent_limit]],
    }


def _serialize_row(row: TokenUsage) -> dict:
    return {
        "id": str(row.id),
        "capability": row.capability,
        "provider": row.provider,
        "total_tokens": row.total_tokens,
        "estimated_chars": row.estimated_chars,
        "created_at": row.created_at,
    }
