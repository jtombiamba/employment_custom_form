import pytest
from django.core.exceptions import ImproperlyConfigured
from django.test import override_settings

from apps.curriculum.services.embedding import validate_embedding_config


@override_settings(AI_MOCK=True)
def test_validate_passes_for_mock():
    validate_embedding_config()


@override_settings(
    AI_MOCK=False,
    AI_EMBEDDING_PROVIDER="qwen",
    QWEN_API_KEY="k",
    QWEN_EMBEDDING_MODEL="m",
    QWEN_EMBEDDING_BASE_URL="https://ws.example.com/compatible-mode/v1",
)
def test_validate_passes_when_qwen_configured():
    validate_embedding_config()


@override_settings(
    AI_MOCK=False,
    AI_EMBEDDING_PROVIDER="qwen",
    QWEN_API_KEY="",
    QWEN_EMBEDDING_MODEL="m",
    QWEN_EMBEDDING_BASE_URL="https://ws.example.com/compatible-mode/v1",
)
def test_validate_requires_api_key():
    with pytest.raises(ImproperlyConfigured, match="QWEN_API_KEY"):
        validate_embedding_config()


@override_settings(
    AI_MOCK=False,
    AI_EMBEDDING_PROVIDER="qwen",
    QWEN_API_KEY="k",
    QWEN_EMBEDDING_MODEL="",
    QWEN_EMBEDDING_BASE_URL="https://ws.example.com/compatible-mode/v1",
)
def test_validate_requires_model():
    with pytest.raises(ImproperlyConfigured, match="QWEN_EMBEDDING_MODEL"):
        validate_embedding_config()


@override_settings(
    AI_MOCK=False,
    AI_EMBEDDING_PROVIDER="qwen",
    QWEN_API_KEY="k",
    QWEN_EMBEDDING_MODEL="m",
    QWEN_EMBEDDING_BASE_URL="",
)
def test_validate_requires_base_url():
    with pytest.raises(ImproperlyConfigured, match="QWEN_EMBEDDING_BASE_URL"):
        validate_embedding_config()


@override_settings(AI_MOCK=False, AI_EMBEDDING_PROVIDER="gemini")
def test_validate_rejects_unknown_provider():
    with pytest.raises(ImproperlyConfigured, match="gemini"):
        validate_embedding_config()
