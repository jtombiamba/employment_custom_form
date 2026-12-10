import pytest
from django.urls import reverse

from apps.forms.models import Choice, Question

pytestmark = pytest.mark.django_db


def _question_url(form, version):
    return reverse("question-list-create", args=[form.id, version.id])


def test_add_question_auto_orders(auth_client, form, version):
    resp = auth_client.post(
        _question_url(form, version),
        {"question_type": "short_text", "title": "Q1"},
        format="json",
    )
    assert resp.status_code == 201
    assert resp.data["order_index"] == 1

    resp2 = auth_client.post(
        _question_url(form, version),
        {"question_type": "short_text", "title": "Q2"},
        format="json",
    )
    assert resp2.status_code == 201
    assert resp2.data["order_index"] == 2


def test_add_question_with_choices(auth_client, form, version):
    resp = auth_client.post(
        _question_url(form, version),
        {
            "question_type": "single_choice",
            "title": "Favorite color",
            "choices": [
                {"order_index": 0, "label": "Red", "value": "red"},
                {"order_index": 1, "label": "Blue", "value": "blue"},
            ],
        },
        format="json",
    )

    assert resp.status_code == 201
    question = Question.objects.get(form_version=version, title="Favorite color")
    assert question.choices.count() == 2


def test_list_questions(auth_client, form, version):
    Question.objects.create(
        form_version=version, order_index=0, question_type="short_text", title="Q1"
    )

    resp = auth_client.get(_question_url(form, version))

    assert resp.status_code == 200
    assert len(resp.data) == 1


def test_update_question(auth_client, form, version):
    question = Question.objects.create(
        form_version=version, order_index=0, question_type="short_text", title="Old"
    )

    resp = auth_client.patch(
        reverse(
            "question-detail", args=[form.id, version.id, question.id]
        ),
        {"title": "New"},
        format="json",
    )

    assert resp.status_code == 200
    question.refresh_from_db()
    assert question.title == "New"


def test_delete_question(auth_client, form, version):
    question = Question.objects.create(
        form_version=version, order_index=0, question_type="short_text", title="Q1"
    )

    resp = auth_client.delete(
        reverse("question-detail", args=[form.id, version.id, question.id])
    )

    assert resp.status_code == 204
    assert not Question.objects.filter(id=question.id).exists()


def test_reorder_questions(auth_client, form, version):
    q1 = Question.objects.create(
        form_version=version, order_index=0, question_type="short_text", title="Q1"
    )
    q2 = Question.objects.create(
        form_version=version, order_index=1, question_type="short_text", title="Q2"
    )

    resp = auth_client.post(
        reverse("question-reorder", args=[form.id, version.id]),
        {"question_ids": [str(q2.id), str(q1.id)]},
        format="json",
    )

    assert resp.status_code == 200
    q1.refresh_from_db()
    q2.refresh_from_db()
    assert q1.order_index == 1
    assert q2.order_index == 0


def test_reorder_with_invalid_id_raises_validation(auth_client, form, version):
    import uuid

    resp = auth_client.post(
        reverse("question-reorder", args=[form.id, version.id]),
        {"question_ids": [str(uuid.uuid4())]},
        format="json",
    )

    assert resp.status_code == 400


def test_cannot_modify_validated_version(auth_client, form, version):
    version.status = "validated"
    version.save()

    resp = auth_client.post(
        _question_url(form, version),
        {"question_type": "short_text", "title": "Q1"},
        format="json",
    )
    assert resp.status_code == 403


def test_choice_created_on_question(auth_client, form, version):
    question = Question.objects.create(
        form_version=version, order_index=0, question_type="single_choice", title="Q1"
    )
    Choice.objects.create(question=question, order_index=0, label="Yes", value="yes")

    assert question.choices.count() == 1
    assert question.choices.first().value == "yes"
