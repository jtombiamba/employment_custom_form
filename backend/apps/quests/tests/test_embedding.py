import pytest
from django.test import override_settings

from apps.quests.services.providers.base import EmbeddingError
from apps.quests.services.providers.mock import MockEmbeddingProvider
from apps.quests.services.providers.qwen import QwenEmbeddingProvider


class FakeEmbedding:
    def __init__(self, embedding):
        self.embedding = embedding


class FakeEmbeddingResponse:
    def __init__(self, vectors):
        self.data = [FakeEmbedding(v) for v in vectors]


class FakeEmbeddings:
    def __init__(self, vectors):
        self._vectors = vectors
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return FakeEmbeddingResponse(self._vectors)


class FakeEmbeddingClient:
    def __init__(self, vectors):
        self.embeddings = FakeEmbeddings(vectors)


@override_settings(
    AI_MOCK=False,
    QWEN_API_KEY="test-key",
    QWEN_EMBEDDING_MODEL="qwen3.7-text-embedding",
    QWEN_EMBEDDING_BASE_URL="https://ws.example.com/compatible-mode/v1",
)
def test_qwen_embedding_request_shape():
    vectors = [[0.1, 0.2], [0.3, 0.4]]
    client = FakeEmbeddingClient(vectors)
    result = QwenEmbeddingProvider(client=client).embed(["chat", "maths"])
    assert result == vectors
    assert client.embeddings.kwargs["model"] == "qwen3.7-text-embedding"
    assert client.embeddings.kwargs["input"] == ["chat", "maths"]


@override_settings(
    AI_MOCK=False,
    QWEN_EMBEDDING_BASE_URL="https://ws.example.com/compatible-mode/v1",
)
def test_qwen_embedding_client_uses_dedicated_base_url():
    from apps.quests.services.providers._clients import qwen_embedding_client

    client = qwen_embedding_client()
    assert (
        str(client.base_url).rstrip("/") == "https://ws.example.com/compatible-mode/v1"
    )


def test_mock_embedding_is_deterministic_and_consistent():
    provider = MockEmbeddingProvider()
    first = provider.embed(["addition", "lecture"])
    second = provider.embed(["addition", "lecture"])
    assert first == second
    assert len(first) == 2
    assert len(first[0]) == len(first[1])


@override_settings(AI_MOCK=False, QWEN_API_KEY="", QWEN_EMBEDDING_MODEL="m")
def test_qwen_embedding_requires_api_key():
    provider = QwenEmbeddingProvider(client=FakeEmbeddingClient([[0.1]]))
    with pytest.raises(EmbeddingError, match="QWEN_API_KEY"):
        provider.embed(["chat"])


@override_settings(AI_MOCK=False, QWEN_API_KEY="k", QWEN_EMBEDDING_MODEL="")
def test_qwen_embedding_requires_model():
    provider = QwenEmbeddingProvider(client=FakeEmbeddingClient([[0.1]]))
    with pytest.raises(EmbeddingError, match="QWEN_EMBEDDING_MODEL"):
        provider.embed(["chat"])


@override_settings(
    AI_MOCK=False,
    QWEN_API_KEY="k",
    QWEN_EMBEDDING_MODEL="m",
    QWEN_EMBEDDING_BASE_URL="",
)
def test_qwen_embedding_requires_base_url():
    provider = QwenEmbeddingProvider(client=FakeEmbeddingClient([[0.1]]))
    with pytest.raises(EmbeddingError, match="QWEN_EMBEDDING_BASE_URL"):
        provider.embed(["chat"])
