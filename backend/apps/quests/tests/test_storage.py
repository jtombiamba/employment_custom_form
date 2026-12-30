"""Tests for the RustFS storage backend's public URL signing."""

from unittest import mock

import pytest
from django.test import override_settings

from config.storage import RustFSStorage


@pytest.fixture
def storage():
    return RustFSStorage(
        endpoint_url="http://rustfs:9000",
        access_key="ak",
        secret_key="sk",
        bucket_name="form-pdfs",
        use_ssl=False,
    )


def test_public_endpoint_falls_back_to_endpoint():
    with override_settings(RUSTFS_PUBLIC_ENDPOINT=""):
        storage = RustFSStorage(
            endpoint_url="http://rustfs:9000",
            access_key="ak",
            secret_key="sk",
            bucket_name="form-pdfs",
            use_ssl=False,
        )
    assert storage.public_endpoint_url == "http://rustfs:9000"


def test_url_signs_against_public_endpoint(storage):
    storage.public_endpoint_url = "http://localhost:9000"

    client = mock.Mock()
    client.generate_presigned_url.return_value = (
        "http://localhost:9000/form-pdfs/tts/x.mp3?X-Amz-Signature=abc"
    )

    bucket = mock.Mock()
    bucket.name = "form-pdfs"

    with (
        mock.patch.object(
            type(storage), "bucket", new_callable=mock.PropertyMock, return_value=bucket
        ),
        mock.patch.object(storage, "_get_public_client", return_value=client),
    ):
        url = storage.url("tts/x.mp3")

    assert url.startswith("http://localhost:9000/")
    params = client.generate_presigned_url.call_args.kwargs["Params"]
    assert params["Bucket"] == "form-pdfs"
    assert params["Key"] == "tts/x.mp3"


def test_url_delegates_to_super_when_no_public_endpoint(storage):
    storage.public_endpoint_url = ""

    with (
        mock.patch.object(storage, "_get_public_client") as public_client,
        mock.patch(
            "config.storage.S3Boto3Storage.url", return_value="http://rustfs:9000/x"
        ),
    ):
        url = storage.url("tts/x.mp3")

    assert url == "http://rustfs:9000/x"
    public_client.assert_not_called()


def test_public_client_uses_public_endpoint(storage):
    storage.public_endpoint_url = "http://localhost:9000"

    session = mock.Mock()
    client = mock.Mock()
    session.client.return_value = client

    with mock.patch.object(storage, "_create_session", return_value=session):
        assert storage._get_public_client() is client

    session.client.assert_called_once_with(
        "s3",
        region_name=storage.region_name,
        use_ssl=storage.use_ssl,
        endpoint_url="http://localhost:9000",
        config=storage.client_config,
        verify=storage.verify,
    )
