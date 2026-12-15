import hashlib
import secrets

import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from apps.forms.models import Form, FormVersion, Question
from apps.responses.models import (
    Answer,
    FormSend,
    IntervieweeToken,
    Response,
)

User = get_user_model()


@pytest.fixture
def user():
    return User.objects.create_user(email="manager@example.com", password="pass12345")


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def auth_client(api_client, user):
    api_client.force_authenticate(user=user)
    return api_client


@pytest.fixture
def submitted_response(user):
    """Build a completed form send with a submitted response + answers."""
    form = Form.objects.create(owner=user, title="Enquête", description="Desc")
    version = FormVersion.objects.create(form=form)
    q1 = Question.objects.create(
        form_version=version, order_index=0, question_type="short_text", title="Q1"
    )
    q2 = Question.objects.create(
        form_version=version, order_index=1, question_type="short_text", title="Q2"
    )

    form_send = FormSend.objects.create(
        form_version=version,
        sent_by=user,
        expires_at=timezone.now() + timezone.timedelta(days=7),
    )

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    token = IntervieweeToken.objects.create(
        form_send=form_send,
        email="interviewee@example.com",
        token_hash=token_hash,
        status="completed",
    )

    response = Response.objects.create(
        interview_token=token, response_data={"answers": {}}
    )
    Answer.objects.create(response=response, question=q1, value="hello")
    Answer.objects.create(response=response, question=q2, value="world")

    return {
        "form": form,
        "version": version,
        "form_send": form_send,
        "token": token,
        "raw_token": raw_token,
        "response": response,
    }
