"""Tests for the OpenTelemetry tracing bootstrap in ``config.tracing``."""

from config import tracing


def test_enabled_is_false_without_endpoint(monkeypatch):
    monkeypatch.delenv(tracing._ENDPOINT_ENV, raising=False)
    assert tracing.enabled() is False


def test_enabled_is_true_with_endpoint(monkeypatch):
    monkeypatch.setenv(tracing._ENDPOINT_ENV, "http://tempo:4318")
    assert tracing.enabled() is True


def test_init_tracing_is_a_noop_without_endpoint(monkeypatch):
    from opentelemetry import trace
    from opentelemetry.trace import ProxyTracerProvider

    monkeypatch.delenv(tracing._ENDPOINT_ENV, raising=False)
    monkeypatch.setattr(tracing, "_INITIALIZED", False)

    tracing.init_tracing("kids-learning-game")

    assert tracing._INITIALIZED is False
    assert isinstance(trace.get_tracer_provider(), ProxyTracerProvider)


def test_init_tracing_configures_provider_and_instruments(monkeypatch):
    called = {}

    def fake_configure(endpoint, service):
        called["endpoint"] = endpoint
        called["service"] = service

    monkeypatch.setenv(tracing._ENDPOINT_ENV, "http://tempo:4318")
    monkeypatch.setattr(tracing, "_INITIALIZED", False)
    monkeypatch.setattr(tracing, "_configure_provider", fake_configure)
    monkeypatch.setattr(
        tracing, "_instrument_django", lambda: called.setdefault("django", True)
    )
    monkeypatch.setattr(
        tracing, "_instrument_celery", lambda: called.setdefault("celery", True)
    )
    monkeypatch.setattr(
        tracing, "_instrument_db", lambda: called.setdefault("db", True)
    )

    tracing.init_tracing("kids-learning-game-worker")

    assert called["endpoint"] == "http://tempo:4318"
    assert called["service"] == "kids-learning-game-worker"
    assert called["django"] is True
    assert called["celery"] is True
    assert called["db"] is True
    assert tracing._INITIALIZED is True


def test_correlation_id_returns_none_without_guid(monkeypatch):
    from django_guid import clear_guid

    monkeypatch.setenv(tracing._ENDPOINT_ENV, "http://tempo:4318")
    clear_guid()
    assert tracing.correlation_id() is None


def test_correlation_id_returns_current_guid(monkeypatch):
    from django_guid import clear_guid, set_guid

    monkeypatch.setenv(tracing._ENDPOINT_ENV, "http://tempo:4318")
    set_guid("abc123")
    try:
        assert tracing.correlation_id() == "abc123"
    finally:
        clear_guid()


def test_service_name_default_and_override(monkeypatch):
    monkeypatch.delenv(tracing._SERVICE_ENV, raising=False)
    assert tracing.service_name("fallback") == "fallback"
    monkeypatch.setenv(tracing._SERVICE_ENV, "")
    assert tracing.service_name("fallback") == "fallback"
    monkeypatch.setenv(tracing._SERVICE_ENV, "explicit")
    assert tracing.service_name("fallback") == "explicit"


def test_instrument_db_instruments_both_drivers(monkeypatch):
    called = {}

    monkeypatch.setattr(
        tracing, "_instrument_psycopg2", lambda: called.setdefault("psycopg2", True)
    )
    monkeypatch.setattr(
        tracing, "_instrument_redis", lambda: called.setdefault("redis", True)
    )

    tracing._instrument_db()

    assert called["psycopg2"] is True
    assert called["redis"] is True


def test_instrument_psycopg2_swallows_missing_driver(monkeypatch):
    import builtins

    real_import = builtins.__import__

    def boom(name, *args, **kwargs):
        if name == "opentelemetry.instrumentation.psycopg2":
            raise ImportError("psycopg2 instrumentation unavailable")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", boom)

    assert tracing._instrument_psycopg2() is None


def test_instrument_redis_swallows_missing_driver(monkeypatch):
    import builtins

    real_import = builtins.__import__

    def boom(name, *args, **kwargs):
        if name == "opentelemetry.instrumentation.redis":
            raise ImportError("redis instrumentation unavailable")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", boom)

    assert tracing._instrument_redis() is None


def test_set_span_attribute_is_noop_without_recording_span(monkeypatch):
    monkeypatch.delenv(tracing._ENDPOINT_ENV, raising=False)
    assert tracing.set_span_attribute("service.foo", "bar") is None
