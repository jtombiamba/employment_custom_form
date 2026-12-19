from django.test import override_settings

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


@override_settings(AI_MOCK=False, QWEN_EMBEDDING_MODEL="text-embedding-v3")
def test_qwen_embedding_request_shape():
    vectors = [[0.1, 0.2], [0.3, 0.4]]
    client = FakeEmbeddingClient(vectors)
    result = QwenEmbeddingProvider(client=client).embed(["chat", "maths"])
    assert result == vectors
    assert client.embeddings.kwargs["model"] == "text-embedding-v3"
    assert client.embeddings.kwargs["input"] == ["chat", "maths"]


def test_mock_embedding_is_deterministic_and_consistent():
    provider = MockEmbeddingProvider()
    first = provider.embed(["addition", "lecture"])
    second = provider.embed(["addition", "lecture"])
    assert first == second
    assert len(first) == 2
    assert len(first[0]) == len(first[1])
