"""Write-side helpers for runtime model overrides.

Every change is persisted to Postgres (source of truth) and mirrored to Redis so
workers pick it up without a redeploy. Redis mirroring is best-effort: the DB
write always succeeds even when Redis is down.
"""

from apps.aisettings.models import RuntimeModelSetting
from apps.aisettings.selectors import list_enabled_runtime_models
from apps.aisettings.services.redis import get_runtime_store


def save_runtime_model(
    *, key: str, value: str, enabled: bool = True, store=None
) -> RuntimeModelSetting:
    """Create or update the override for ``key`` and mirror it to Redis."""
    store = store or get_runtime_store()
    setting, _ = RuntimeModelSetting.objects.update_or_create(
        key=key,
        defaults={"value": value, "enabled": enabled},
    )
    if enabled:
        store.set(key, value)
    else:
        store.delete(key)
    return setting


def delete_runtime_model(key: str, store=None) -> None:
    """Remove the override for ``key`` from Postgres and Redis."""
    store = store or get_runtime_store()
    RuntimeModelSetting.objects.filter(key=key).delete()
    store.delete(key)


def sync_runtime_models_to_redis(store=None) -> None:
    """Push every enabled override to Redis (backfill/repair after a Redis reset)."""
    store = store or get_runtime_store()
    for setting in list_enabled_runtime_models():
        store.set(setting.key, setting.value)
