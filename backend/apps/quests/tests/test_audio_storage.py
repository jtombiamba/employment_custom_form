"""Tests for audio URL generation."""

from unittest import mock

from django.test import override_settings

from apps.quests.services.audio_storage import audio_url
from config.storage import RustFSStorage


def _make_storage(public_endpoint):
    return RustFSStorage(
        endpoint_url="http://rustfs:9000",
        access_key="ak",
        secret_key="sk",
        bucket_name="form-pdfs",
        use_ssl=False,
    )


def test_audio_url_uses_public_endpoint_not_internal():
    with override_settings(RUSTFS_PUBLIC_ENDPOINT="http://localhost:9000"):
        storage = _make_storage("http://localhost:9000")

        client = mock.Mock()
        client.generate_presigned_url.return_value = (
            "http://localhost:9000/form-pdfs/tts/x.mp3?X-Amz-Signature=abc"
        )
        bucket = mock.Mock()
        bucket.name = "form-pdfs"

        with (
            mock.patch.object(
                type(storage),
                "bucket",
                new_callable=mock.PropertyMock,
                return_value=bucket,
            ),
            mock.patch.object(storage, "_get_public_client", return_value=client),
            mock.patch("apps.quests.services.audio_storage.storages") as storages_mock,
        ):
            storages_mock.__getitem__.return_value = storage
            url = audio_url("tts/x.mp3")

    assert url.startswith("http://localhost:9000/")
    assert "rustfs:9000" not in url


def test_audio_url_prefers_media_cdn():
    with override_settings(MEDIA_CDN_URL="https://cdn.example.com"):
        assert audio_url("tts/x.mp3") == "https://cdn.example.com/tts/x.mp3"
