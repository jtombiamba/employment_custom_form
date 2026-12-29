"""Tests for the Celery worker metrics server (multiprocess aggregation)."""

from apps.metrics import worker as worker_module
from apps.metrics.metrics import CIRCUIT_BREAKER_STATE


def _collector_type_names(registry):
    return {type(collector).__name__ for collector in registry._collector_to_names}


def test_multiproc_dir_reads_env(monkeypatch):
    monkeypatch.delenv("PROMETHEUS_MULTIPROC_DIR", raising=False)
    assert worker_module._multiproc_dir() is None

    monkeypatch.setenv("PROMETHEUS_MULTIPROC_DIR", "/tmp/metrics")
    assert worker_module._multiproc_dir() == "/tmp/metrics"


def test_ensure_multiproc_dir_creates_directory(monkeypatch, tmp_path):
    target = tmp_path / "multiproc"
    monkeypatch.setenv("PROMETHEUS_MULTIPROC_DIR", str(target))

    worker_module._ensure_multiproc_dir()

    assert target.is_dir()


def test_ensure_multiproc_dir_noop_when_unset(monkeypatch):
    monkeypatch.delenv("PROMETHEUS_MULTIPROC_DIR", raising=False)

    worker_module._ensure_multiproc_dir()


def test_build_worker_registry_without_multiproc(monkeypatch):
    monkeypatch.delenv("PROMETHEUS_MULTIPROC_DIR", raising=False)

    registry = worker_module._build_worker_registry()
    types = _collector_type_names(registry)

    assert "MultiProcessCollector" not in types
    assert {
        "WorkerMemoryCollector",
        "ProcessCollector",
        "PlatformCollector",
        "GCCollector",
    } <= types


def test_build_worker_registry_with_multiproc(monkeypatch, tmp_path):
    monkeypatch.setenv("PROMETHEUS_MULTIPROC_DIR", str(tmp_path))

    registry = worker_module._build_worker_registry()

    assert "MultiProcessCollector" in _collector_type_names(registry)


def test_circuit_breaker_gauge_uses_max_multiprocess_mode():
    assert CIRCUIT_BREAKER_STATE._multiprocess_mode == "max"
