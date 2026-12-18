import pytest
from django.conf import settings
from django.core import mail
from rest_framework.test import APIClient

from apps.jobs import service
from apps.jobs.models import Job

pytestmark = pytest.mark.django_db


@pytest.fixture
def api_client():
    return APIClient()


class TestContactEndpoint:
    def test_valid_submission_enqueues_job_and_sends_email(self, api_client):
        resp = api_client.post(
            "/api/contact/",
            {
                "name": "Alice Parent",
                "email": "alice@example.com",
                "subject": "Question sur les crédits",
                "message": "Comment sont dépensés les crédits ?",
            },
            format="json",
        )

        assert resp.status_code == 201
        assert resp.data["message"] == "Message envoyé avec succès"

        job = Job.objects.get(name="accounts.send_contact_message")
        assert job.status == "pending"

        service.run_job(job.id)

        assert len(mail.outbox) == 1
        sent = mail.outbox[0]
        assert sent.subject == "[Contact] Question sur les crédits"
        assert sent.to == [settings.CONTACT_EMAIL]
        assert "alice@example.com" in sent.body

    def test_missing_fields_are_rejected(self, api_client):
        resp = api_client.post("/api/contact/", {}, format="json")
        assert resp.status_code == 400
        assert Job.objects.count() == 0

    def test_invalid_email_is_rejected(self, api_client):
        resp = api_client.post(
            "/api/contact/",
            {
                "name": "Alice",
                "email": "not-an-email",
                "subject": "Test",
                "message": "Bonjour",
            },
            format="json",
        )
        assert resp.status_code == 400
        assert Job.objects.count() == 0

    def test_blank_text_is_rejected(self, api_client):
        resp = api_client.post(
            "/api/contact/",
            {
                "name": "   ",
                "email": "alice@example.com",
                "subject": "   ",
                "message": "   ",
            },
            format="json",
        )
        assert resp.status_code == 400
        assert Job.objects.count() == 0
