import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db


class TestPublicMyResponseQueryCount:
    def test_my_response_constant_queries(
        self, api_client, submitted_response, django_assert_num_queries
    ):
        raw_token = submitted_response["raw_token"]

        with django_assert_num_queries(4):
            resp = api_client.get(reverse("public-my-response", args=[raw_token]))

        assert resp.status_code == 200
        assert len(resp.data["answers"]) == 2


class TestResponseListQueryCount:
    def test_list_responses_constant_queries(
        self, auth_client, submitted_response, django_assert_num_queries
    ):
        form = submitted_response["form"]
        version = submitted_response["version"]

        with django_assert_num_queries(5):
            resp = auth_client.get(reverse("response-list", args=[form.id, version.id]))

        assert resp.status_code == 200
        assert len(resp.data) == 1
        assert len(resp.data[0]["answers"]) == 2


class TestResponseDetailQueryCount:
    def test_retrieve_response_constant_queries(
        self, auth_client, submitted_response, django_assert_num_queries
    ):
        form = submitted_response["form"]
        version = submitted_response["version"]
        response = submitted_response["response"]

        with django_assert_num_queries(5):
            resp = auth_client.get(
                reverse("response-detail", args=[form.id, version.id, response.id])
            )

        assert resp.status_code == 200
        assert len(resp.data["answers"]) == 2
