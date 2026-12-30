"""Tests for the opt-in handwriting image storage service."""

from unittest import mock

from django.test import override_settings

from apps.quests.services.image_storage import (
    handwriting_url,
    store_handwriting_image,
)


def test_handwriting_url_prefers_media_cdn():
    with override_settings(MEDIA_CDN_URL="https://cdn.example.com"):
        assert (
            handwriting_url("handwriting/x.png")
            == "https://cdn.example.com/handwriting/x.png"
        )


def test_handwriting_url_falls_back_to_storage():
    storage = mock.Mock()
    storage.url.return_value = "/media/handwriting/x.png"

    with (
        override_settings(MEDIA_CDN_URL=""),
        mock.patch("apps.quests.services.image_storage.storages") as storages_mock,
    ):
        storages_mock.__getitem__.return_value = storage
        assert handwriting_url("handwriting/x.png") == "/media/handwriting/x.png"


def test_store_handwriting_image_delegates_to_storage():
    storage = mock.Mock()
    storage.save.return_value = "handwriting/x.png"

    with mock.patch("apps.quests.services.image_storage.storages") as storages_mock:
        storages_mock.__getitem__.return_value = storage
        result = store_handwriting_image("handwriting/x.png", b"png-bytes")

    assert result == "handwriting/x.png"
    storage.save.assert_called_once()
