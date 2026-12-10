import pytest
from django.urls import reverse

from apps.forms.models import Choice, FormVersion, Question

pytestmark = pytest.mark.django_db


def test_create_version(auth_client, form):
    resp = auth_client.post(
        reverse("form-version-create", args=[form.id]), format="json"
    )

    assert resp.status_code == 201
    assert resp.data["id"]
    version = FormVersion.objects.get(id=resp.data["id"])
    assert version.version_number == 1
    assert version.status == "draft"


def test_create_version_increments_number(auth_client, form):
    first = FormVersion.objects.create(form=form)
    first.refresh_from_db()
    assert first.version_number == 1

    resp = auth_client.post(
        reverse("form-version-create", args=[form.id]), format="json"
    )
    assert resp.status_code == 201

    second = FormVersion.objects.get(id=resp.data["id"])
    assert second.version_number == 2


def test_list_versions(auth_client, form):
    FormVersion.objects.create(form=form)

    resp = auth_client.get(reverse("form-version-list", args=[form.id]))

    assert resp.status_code == 200
    assert len(resp.data) == 1


def test_non_owner_cannot_create_version(other_client, form):
    resp = other_client.post(
        reverse("form-version-create", args=[form.id]), format="json"
    )
    assert resp.status_code == 404


def test_validate_version_builds_snapshot(auth_client, form, version):
    question = Question.objects.create(
        form_version=version,
        order_index=0,
        question_type="single_choice",
        title="Q1",
        label="First question",
        is_required=True,
    )
    Choice.objects.create(question=question, order_index=0, label="Yes", value="yes")

    resp = auth_client.post(
        reverse("form-version-validate", args=[form.id, version.id]), format="json"
    )

    assert resp.status_code == 200
    version.refresh_from_db()
    assert version.status == "validated"
    assert version.validated_at is not None

    snapshot = version.schema_snapshot
    assert len(snapshot["questions"]) == 1
    assert snapshot["questions"][0]["id"] == str(question.id)
    assert snapshot["questions"][0]["choices"][0]["value"] == "yes"


def test_validate_non_draft_version_denied(auth_client, form, version):
    version.status = "validated"
    version.save()

    resp = auth_client.post(
        reverse("form-version-validate", args=[form.id, version.id]), format="json"
    )
    assert resp.status_code == 403


def test_validate_missing_version_returns_404(auth_client, form, version):
    import uuid

    missing = uuid.uuid4()
    resp = auth_client.post(
        reverse("form-version-validate", args=[form.id, missing]), format="json"
    )
    assert resp.status_code == 404


def test_unvalidate_reopens_validated_version(auth_client, form, version):
    version.status = "validated"
    version.validated_at = "2026-01-01T00:00:00Z"
    version.schema_snapshot = {"questions": []}
    version.save()

    resp = auth_client.post(
        reverse("form-version-unvalidate", args=[form.id, version.id]), format="json"
    )

    assert resp.status_code == 200
    version.refresh_from_db()
    assert version.status == "draft"
    assert version.validated_at is None
    assert version.schema_snapshot is None


def test_unvalidate_draft_version_denied(auth_client, form, version):
    resp = auth_client.post(
        reverse("form-version-unvalidate", args=[form.id, version.id]), format="json"
    )
    assert resp.status_code == 403


def test_unvalidate_published_version_denied(auth_client, form, version):
    version.status = "published"
    version.save()

    resp = auth_client.post(
        reverse("form-version-unvalidate", args=[form.id, version.id]), format="json"
    )
    assert resp.status_code == 403
