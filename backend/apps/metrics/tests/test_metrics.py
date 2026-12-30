"""Tests for the Prometheus metrics package.

The database-derived collector and the worker-memory collector are exercised
directly (without the global registry) so assertions are deterministic, while
the ``/metrics`` endpoint is checked end-to-end for presence and gating.
"""

from datetime import UTC, datetime, timedelta

import pytest
from django.urls import reverse

from apps.metrics import metrics as metrics_module
from apps.metrics.collectors import (
    BusinessMetricsCollector,
    WorkerMemoryCollector,
    _histogram_buckets,
)
from apps.metrics.metrics import (
    CIRCUIT_BREAKER_STATE,
    DICTATIONS_CREATED,
)


def _samples_by_name(families):
    grouped = {}
    for family in families:
        for sample in family.samples:
            grouped.setdefault(sample.name, []).append(sample)
    return grouped


# --- endpoint ----------------------------------------------------------------


@pytest.mark.django_db
def test_metrics_endpoint_returns_expected_names(client):
    response = client.get(reverse("metrics"))

    assert response.status_code == 200
    body = response.content.decode()
    for name in (
        "kids_jobs",
        "kids_quests_created_total",
        "kids_challenges_created_total",
        "kids_ai_calls_total",
        "kids_ai_call_duration_seconds",
    ):
        assert name in body


@pytest.mark.django_db
def test_metrics_endpoint_disabled_returns_404(client, settings):
    settings.METRICS_ENABLED = False

    response = client.get(reverse("metrics"))

    assert response.status_code == 404


# --- histogram helper --------------------------------------------------------


def test_histogram_buckets_accumulate_and_sum():
    buckets, total = _histogram_buckets([0.5, 1.5, 2.5], [1.0, 2.0, 3.0])

    assert buckets == [
        ("1.0", 1.0),
        ("2.0", 2.0),
        ("3.0", 3.0),
        ("+Inf", 3.0),
    ]
    assert total == 4.5


def test_histogram_buckets_empty_input():
    buckets, total = _histogram_buckets([], [1.0, 2.0])

    assert buckets == [("1.0", 0.0), ("2.0", 0.0), ("+Inf", 0.0)]
    assert total == 0.0


# --- business collector (DB-derived) -----------------------------------------


@pytest.mark.django_db
def test_business_collector_reports_job_status_counts():
    from apps.jobs.models import Job

    Job.objects.create(name="a", status="dead")
    Job.objects.create(name="b", status="succeeded")
    Job.objects.create(name="c", status="pending")

    samples = _samples_by_name(BusinessMetricsCollector().collect())
    jobs = {tuple(s.labels.items()): s.value for s in samples["kids_jobs"]}

    assert jobs == {
        (("status", "dead"),): 1.0,
        (("status", "succeeded"),): 1.0,
        (("status", "pending"),): 1.0,
    }


@pytest.mark.django_db
def test_business_collector_reports_job_durations():
    from apps.jobs.models import Job

    now = datetime.now(UTC)
    Job.objects.create(name="a", status="succeeded")
    Job.objects.filter(name="a").update(
        locked_at=now - timedelta(seconds=5), updated_at=now
    )

    samples = _samples_by_name(BusinessMetricsCollector().collect())
    duration_sum = samples["kids_job_duration_seconds_sum"][0].value
    duration_count = samples["kids_job_duration_seconds_count"][0].value

    assert duration_count == 1.0
    assert 4.0 < duration_sum < 6.0


@pytest.mark.django_db
def test_business_collector_reports_attempts_before_success():
    from apps.jobs.models import Job

    Job.objects.create(name="first-try", status="succeeded", attempts=0)
    Job.objects.create(name="retried", status="succeeded", attempts=2)
    Job.objects.create(name="dead", status="dead", attempts=5)

    samples = _samples_by_name(BusinessMetricsCollector().collect())
    count = samples["kids_job_attempts_before_success_count"][0].value
    total = samples["kids_job_attempts_before_success_sum"][0].value

    assert count == 2.0
    assert total == 2.0


@pytest.mark.django_db
def test_business_collector_reports_token_usage():
    from apps.accounts.models import User
    from apps.quests.models import TokenUsage

    owner = User.objects.create_user(email="m@example.com", password="x")
    TokenUsage.objects.create(
        capability="text",
        provider="qwen",
        prompt_tokens=10,
        completion_tokens=5,
        total_tokens=15,
    )
    TokenUsage.objects.create(
        capability="text",
        provider="qwen",
        prompt_tokens=1,
        completion_tokens=1,
        total_tokens=2,
    )
    TokenUsage.objects.create(
        capability="tts",
        provider="gemini",
        prompt_tokens=3,
        completion_tokens=7,
        total_tokens=10,
        owner=owner,
    )

    samples = _samples_by_name(BusinessMetricsCollector().collect())

    def value_for(name, labels):
        for sample in samples[name]:
            if all(sample.labels[k] == v for k, v in labels.items()):
                return sample.value
        return None

    assert (
        value_for("kids_ai_calls_total", {"capability": "text", "provider": "qwen"})
        == 2.0
    )
    assert (
        value_for("kids_ai_tokens_total", {"capability": "text", "provider": "qwen"})
        == 17.0
    )
    assert (
        value_for(
            "kids_ai_prompt_tokens_total", {"capability": "tts", "provider": "gemini"}
        )
        == 3.0
    )
    assert (
        value_for(
            "kids_ai_completion_tokens_total",
            {"capability": "tts", "provider": "gemini"},
        )
        == 7.0
    )


# --- worker memory collector -------------------------------------------------


class _FakeMemoryInfo:
    def __init__(self, rss):
        self.rss = rss


class _FakeChild:
    def __init__(self, pid, rss):
        self.pid = pid
        self._rss = rss

    def memory_info(self):
        return _FakeMemoryInfo(self._rss)


class _FakeParent:
    def __init__(self, children):
        self._children = children

    def children(self, recursive=False):
        return self._children


def test_worker_memory_collector_reports_each_child(monkeypatch):
    monkeypatch.setattr(
        "apps.metrics.collectors.psutil.Process",
        lambda: _FakeParent([_FakeChild(11, 100), _FakeChild(22, 200)]),
    )

    samples = _samples_by_name(WorkerMemoryCollector().collect())
    by_pid = {
        s.labels["pid"]: s.value for s in samples["kids_celery_worker_mem_rss_bytes"]
    }

    assert by_pid == {"11": 100.0, "22": 200.0}
    assert samples["kids_celery_worker_mem_rss_total_bytes"][0].value == 300.0


# --- record helpers ----------------------------------------------------------


def test_record_challenge_created_increments_input_type_and_dictation():
    before_dictation = DICTATIONS_CREATED._value.get()
    before = metrics_module.CHALLENGES_CREATED.labels(input_type="dictee")._value.get()

    metrics_module.record_challenge_created("dictee")

    assert (
        metrics_module.CHALLENGES_CREATED.labels(input_type="dictee")._value.get()
        == before + 1
    )
    assert DICTATIONS_CREATED._value.get() == before_dictation + 1


def test_record_challenge_created_non_dictation_does_not_count_dictation():
    before = DICTATIONS_CREATED._value.get()

    metrics_module.record_challenge_created("number_pad")

    assert DICTATIONS_CREATED._value.get() == before


def test_set_circuit_breaker_state_records_gauge_value():
    gauge = CIRCUIT_BREAKER_STATE.labels(capability="text", provider="qwen")

    metrics_module.set_circuit_breaker_state("text", "qwen", 1)

    assert gauge._value.get() == 1.0
