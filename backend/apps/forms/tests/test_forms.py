import pytest
from django.urls import reverse

from apps.forms.models import Form

pytestmark = pytest.mark.django_db


def test_list_forms_only_returns_own_non_archived(auth_client, user, other_user):
    Form.objects.create(owner=user, title="Mine")
    Form.objects.create(owner=other_user, title="Not mine")
    archived = Form.objects.create(owner=user, title="Archived")
    archived.is_archived = True
    archived.save()

    resp = auth_client.get(reverse("form-list-create"))

    assert resp.status_code == 200
    titles = {item["title"] for item in resp.data}
    assert titles == {"Mine"}


def test_list_forms_requires_authentication(api_client):
    resp = api_client.get(reverse("form-list-create"))
    assert resp.status_code == 401


def test_create_form(auth_client, user):
    resp = auth_client.post(
        reverse("form-list-create"),
        {"title": "New Form", "description": "Desc"},
        format="json",
    )

    assert resp.status_code == 201
    assert resp.data["title"] == "New Form"
    assert Form.objects.filter(owner=user, title="New Form").exists()


def test_retrieve_form(auth_client, form):
    resp = auth_client.get(reverse("form-detail", args=[form.id]))

    assert resp.status_code == 200
    assert resp.data["id"] == str(form.id)
    assert resp.data["title"] == "Test Form"


def test_update_form(auth_client, form):
    resp = auth_client.patch(
        reverse("form-detail", args=[form.id]),
        {"title": "Updated"},
        format="json",
    )

    assert resp.status_code == 200
    form.refresh_from_db()
    assert form.title == "Updated"


def test_delete_form_archives_instead_of_deleting(auth_client, form):
    resp = auth_client.delete(reverse("form-detail", args=[form.id]))

    assert resp.status_code == 204
    form.refresh_from_db()
    assert form.is_archived is True
    assert Form.objects.filter(id=form.id).exists()


def test_non_owner_cannot_access_form(other_client, form):
    resp = other_client.get(reverse("form-detail", args=[form.id]))
    assert resp.status_code == 404
