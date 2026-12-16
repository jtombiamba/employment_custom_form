import hashlib
import secrets
from datetime import timedelta

import pytest
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from apps.forms.models import Form, FormVersion
from apps.jobs import service
from apps.jobs.models import Job
from apps.responses.models import FormSend, IntervieweeToken


@pytest.fixture
def validated_version(user):
    form = Form.objects.create(owner=user, title="Enquête", description="Desc")
    return FormVersion.objects.create(form=form, status="validated")


@pytest.fixture
def pending_token(validated_version):
    form_send = FormSend.objects.create(
        form_version=validated_version,
        sent_by=validated_version.form.owner,
        expires_at=timezone.now() + timedelta(days=7),
    )
    raw_token = secrets.token_urlsafe(32)
    token = IntervieweeToken.objects.create(
        form_send=form_send,
        email="interviewee@example.com",
        token_hash=hashlib.sha256(raw_token.encode()).hexdigest(),
    )
    return token, raw_token


def send_url(version):
    return reverse("form-send", args=[version.form_id, version.id])


@pytest.mark.django_db
class TestSendFormJobs:
    def test_send_creates_one_job_per_recipient(self, auth_client, validated_version):
        resp = auth_client.post(
            send_url(validated_version),
            {"emails": "a@example.com;b@example.com"},
            format="json",
        )
        assert resp.status_code == 201

        jobs = Job.objects.filter(name="responses.send_invitation_email")
        assert jobs.count() == 2
        assert all(job.dedupe_key for job in jobs)
        assert mail.outbox == []

    def test_send_job_delivers_email(self, auth_client, validated_version):
        resp = auth_client.post(
            send_url(validated_version), {"emails": "a@example.com"}, format="json"
        )
        assert resp.status_code == 201

        job = Job.objects.get(name="responses.send_invitation_email")
        service.run_job(job.id)

        assert len(mail.outbox) == 1
        assert mail.outbox[0].to == ["a@example.com"]

        job.refresh_from_db()
        assert job.status == "succeeded"

    def test_send_requires_validated_version(self, auth_client, user):
        form = Form.objects.create(owner=user, title="Draft")
        version = FormVersion.objects.create(form=form)
        resp = auth_client.post(
            send_url(version), {"emails": "a@example.com"}, format="json"
        )
        assert resp.status_code == 403


@pytest.mark.django_db(transaction=True)
class TestSendFormOnCommit:
    def test_send_dispatches_emails_on_commit(self, auth_client, validated_version):
        resp = auth_client.post(
            send_url(validated_version), {"emails": "a@example.com"}, format="json"
        )
        assert resp.status_code == 201
        assert len(mail.outbox) == 1
        assert Job.objects.get().status == "succeeded"


@pytest.mark.django_db
class TestSubmitManagerNotification:
    def test_submit_creates_notification_job(self, api_client, pending_token):
        _, raw_token = pending_token
        resp = api_client.post(
            reverse("public-submit", args=[raw_token]), {"answers": {}}, format="json"
        )
        assert resp.status_code == 201

        jobs = Job.objects.filter(name="responses.send_manager_notification")
        assert jobs.count() == 1
        assert mail.outbox == []

    def test_submit_job_notifies_manager(self, api_client, pending_token):
        token, raw_token = pending_token
        resp = api_client.post(
            reverse("public-submit", args=[raw_token]), {"answers": {}}, format="json"
        )
        assert resp.status_code == 201

        job = Job.objects.get(name="responses.send_manager_notification")
        service.run_job(job.id)

        manager_email = token.form_send.form_version.form.owner.email
        assert len(mail.outbox) == 1
        assert mail.outbox[0].to == [manager_email]
