import pytest

from apps.aisettings.services.resolver import resolve_model


def test_returns_default_without_override(store, settings):
    settings.RUNTIME_CONFIG_ENABLED = True
    assert resolve_model("text", "qwen", store=store) == settings.QWEN_MODEL


def test_returns_redis_override(store, settings):
    settings.RUNTIME_CONFIG_ENABLED = True
    store.data["text:qwen"] = "qwen-flash"
    assert resolve_model("text", "qwen", store=store) == "qwen-flash"


def test_caches_override_until_ttl(store, settings, monkeypatch):
    settings.RUNTIME_CONFIG_ENABLED = True
    settings.RUNTIME_CONFIG_CACHE_TTL = 10
    clock = [100.0]
    monkeypatch.setattr(
        "apps.aisettings.services.resolver.time.monotonic", lambda: clock[0]
    )

    store.data["text:qwen"] = "qwen-flash"
    assert resolve_model("text", "qwen", store=store) == "qwen-flash"

    store.data["text:qwen"] = "qwen-plus"
    assert resolve_model("text", "qwen", store=store) == "qwen-flash"

    clock[0] += 11
    assert resolve_model("text", "qwen", store=store) == "qwen-plus"


def test_disabled_skips_redis_and_returns_default(store, settings):
    settings.RUNTIME_CONFIG_ENABLED = False
    store.data["text:qwen"] = "qwen-flash"
    assert resolve_model("text", "qwen", store=store) == settings.QWEN_MODEL


def test_unknown_pair_raises(settings):
    settings.RUNTIME_CONFIG_ENABLED = True
    with pytest.raises(ValueError):
        resolve_model("text", "unknown")


def test_cache_is_scoped_to_default(store, settings):
    settings.RUNTIME_CONFIG_ENABLED = True
    settings.QWEN_MODEL = "qwen-a"
    store.data["text:qwen"] = "override-a"
    assert resolve_model("text", "qwen", store=store) == "override-a"

    settings.QWEN_MODEL = "qwen-b"
    store.data.clear()
    assert resolve_model("text", "qwen", store=store) == "qwen-b"
