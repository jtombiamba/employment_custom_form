import json

import pytest
from django.db import IntegrityError
from django.utils import timezone

from apps.jobs import service
from apps.jobs.handlers import register
from apps.jobs.models import Job
from apps.jobs.tasks import execute_job


@pytest.mark.django_db
class TestJobLifecycle:
    def test_enqueue_creates_pending_job(self):
        job = service.enqueue("test.echo", {"x": 1})
        assert job.status == "pending"
        assert job.attempts == 0
        assert job.run_at is not None

    def test_run_job_marks_succeeded(self):
        calls = []
        register("test.echo")(lambda **kwargs: calls.append(kwargs))
        job = service.enqueue("test.echo", {"x": 1})

        result = service.run_job(job.id)

        job.refresh_from_db()
        assert result is not None
        assert job.status == "succeeded"
        assert calls == [{"x": 1}]

    def test_run_job_reschedules_on_failure(self):
        def boom(**kwargs):
            raise ValueError("boom")

        register("test.boom")(boom)
        job = service.enqueue("test.boom", {})

        service.run_job(job.id)

        job.refresh_from_db()
        assert job.status == "pending"
        assert job.attempts == 1
        assert job.run_at > timezone.now()
        assert "boom" in job.last_error

    def test_run_job_honors_exception_retry_after(self):
        class RateLimited(Exception):
            retry_after = 123.0

        def boom(**kwargs):
            raise RateLimited("quota exhausted")

        register("test.boom.retry_after")(boom)
        job = service.enqueue("test.boom.retry_after", {})

        service.run_job(job.id)

        job.refresh_from_db()
        assert job.status == "pending"
        assert job.attempts == 1
        assert (job.run_at - timezone.now()).total_seconds() == pytest.approx(
            123.0, abs=2
        )

    def test_run_job_dead_letters_after_max_attempts(self):
        def boom(**kwargs):
            raise ValueError("boom")

        register("test.boom.dead")(boom)
        job = service.enqueue("test.boom.dead", {}, max_attempts=2)

        service.run_job(job.id)
        service.run_job(job.id)

        job.refresh_from_db()
        assert job.status == "dead"
        assert job.attempts == 2

    def test_run_job_skips_non_pending_jobs(self):
        register("test.echo.skipped")(lambda **kwargs: None)
        job = service.enqueue("test.echo.skipped", {})
        job.status = "processing"
        job.save(update_fields=["status"])

        assert service.run_job(job.id) is None

    def test_execute_job_result_is_json_serializable(self):
        register("test.echo.json")(lambda **kwargs: None)
        job = service.enqueue("test.echo.json", {"x": 1})

        result = execute_job(str(job.id))

        assert result == {
            "job_id": str(job.id),
            "name": "test.echo.json",
            "status": "succeeded",
        }
        assert json.loads(json.dumps(result)) == result

    def test_execute_job_skipped_result_is_json_serializable(self):
        job = service.enqueue("test.echo.json.skipped", {})
        job.status = "processing"
        job.save(update_fields=["status"])

        result = execute_job(str(job.id))

        assert result == {"status": "skipped", "job_id": str(job.id)}
        assert json.loads(json.dumps(result)) == result

    def test_reap_stuck_jobs_resets_processing(self):
        register("test.echo.reaped")(lambda **kwargs: None)
        job = service.enqueue("test.echo.reaped", {})
        job.status = "processing"
        job.locked_at = timezone.now() - timezone.timedelta(hours=1)
        job.save(update_fields=["status", "locked_at"])

        assert service.reap_stuck_jobs() == 1

        job.refresh_from_db()
        assert job.status == "pending"
        assert job.locked_at is None

    def test_due_job_ids_only_returns_due_pending(self):
        register("test.echo.due")(lambda **kwargs: None)
        due = service.enqueue("test.echo.due", {})
        future = service.enqueue(
            "test.echo.due", {}, run_at=timezone.now() + timezone.timedelta(hours=1)
        )

        due_ids = service.due_job_ids()

        assert due.id in due_ids
        assert future.id not in due_ids

    def test_dedupe_key_is_unique(self):
        register("test.echo.dedupe")(lambda **kwargs: None)
        service.enqueue("test.echo.dedupe", {}, dedupe_key="invite:1")

        with pytest.raises(IntegrityError):
            service.enqueue("test.echo.dedupe", {}, dedupe_key="invite:1")

    def test_enqueue_once_creates_when_absent(self):
        register("test.echo.once")(lambda **kwargs: None)
        job = service.enqueue_once("test.echo.once", {}, dedupe_key="once:1")
        assert job.status == "pending"

    def test_enqueue_once_returns_existing_job(self):
        register("test.echo.once.dup")(lambda **kwargs: None)
        first = service.enqueue_once("test.echo.once.dup", {}, dedupe_key="once:2")
        second = service.enqueue_once("test.echo.once.dup", {}, dedupe_key="once:2")
        assert second.id == first.id
        assert Job.objects.filter(dedupe_key="once:2").count() == 1

    def test_dead_letter_runs_terminal_callback(self):
        calls = []

        def boom(**kwargs):
            raise ValueError("boom")

        register("test.boom.terminal")(boom)
        register("test.boom.terminal__dead")(lambda **kwargs: calls.append(kwargs))

        job = service.enqueue(
            "test.boom.terminal", {"challenge_id": "c1"}, max_attempts=1
        )
        service.run_job(job.id)

        job.refresh_from_db()
        assert job.status == "dead"
        assert calls == [{"challenge_id": "c1"}]
