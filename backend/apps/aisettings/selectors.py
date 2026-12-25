"""Read-only query helpers for runtime model overrides."""

from apps.aisettings.models import RuntimeModelSetting


def list_runtime_models() -> list[RuntimeModelSetting]:
    """Return every runtime model override, ordered by key."""
    return list(RuntimeModelSetting.objects.all())


def get_runtime_model(key: str) -> RuntimeModelSetting | None:
    """Return the override for ``key``, or ``None`` when absent."""
    return RuntimeModelSetting.objects.filter(key=key).first()


def list_enabled_runtime_models() -> list[RuntimeModelSetting]:
    """Return the enabled overrides (the ones mirrored to Redis)."""
    return list(RuntimeModelSetting.objects.filter(enabled=True))
