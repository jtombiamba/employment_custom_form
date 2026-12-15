import pytest
from django.urls import reverse

from apps.forms.models import Choice, Form, FormVersion, Question

pytestmark = pytest.mark.django_db


def _make_form(user, title="Formulaire"):
    form = Form.objects.create(owner=user, title=title)
    version = FormVersion.objects.create(form=form)
    q1 = Question.objects.create(
        form_version=version, order_index=0, question_type="single_choice", title="Q1"
    )
    q2 = Question.objects.create(
        form_version=version, order_index=1, question_type="single_choice", title="Q2"
    )
    Choice.objects.create(question=q1, order_index=0, label="Yes", value="yes")
    Choice.objects.create(question=q2, order_index=0, label="No", value="no")
    return form


class TestFormListQueryCount:
    def test_list_forms_constant_queries(
        self, auth_client, user, django_assert_num_queries
    ):
        for i in range(5):
            _make_form(user, f"Formulaire {i}")

        with django_assert_num_queries(4):
            resp = auth_client.get(reverse("form-list-create"))

        assert resp.status_code == 200
        assert len(resp.data) == 5


class TestFormDetailQueryCount:
    def test_retrieve_form_constant_queries(
        self, auth_client, user, django_assert_num_queries
    ):
        form = _make_form(user)

        with django_assert_num_queries(4):
            resp = auth_client.get(reverse("form-detail", args=[form.id]))

        assert resp.status_code == 200
        assert resp.data["versions_count"] == 1
        assert len(resp.data["latest_version"]["questions"]) == 2


class TestFormVersionListQueryCount:
    def test_list_versions_constant_queries(
        self, auth_client, user, django_assert_num_queries
    ):
        form = Form.objects.create(owner=user, title="F")
        for _ in range(3):
            version = FormVersion.objects.create(form=form)
            question = Question.objects.create(
                form_version=version,
                order_index=0,
                question_type="single_choice",
                title="Q",
            )
            Choice.objects.create(
                question=question, order_index=0, label="Yes", value="yes"
            )

        with django_assert_num_queries(3):
            resp = auth_client.get(reverse("form-version-list", args=[form.id]))

        assert resp.status_code == 200
        assert len(resp.data) == 3


class TestFormVersionDetailQueryCount:
    def test_retrieve_version_constant_queries(
        self, auth_client, user, django_assert_num_queries
    ):
        form = Form.objects.create(owner=user, title="F")
        version = FormVersion.objects.create(form=form)
        for i in range(3):
            question = Question.objects.create(
                form_version=version,
                order_index=i,
                question_type="single_choice",
                title=f"Q{i}",
            )
            Choice.objects.create(
                question=question, order_index=0, label="Yes", value="yes"
            )

        with django_assert_num_queries(3):
            resp = auth_client.get(
                reverse("form-version-detail", args=[form.id, version.id])
            )

        assert resp.status_code == 200
        assert len(resp.data["questions"]) == 3
