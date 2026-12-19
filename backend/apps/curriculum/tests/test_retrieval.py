import pytest
from django.test import override_settings

from apps.curriculum.models import CurriculumChunk, CurriculumDocument
from apps.curriculum.services.retrieval import (
    build_query,
    cosine_similarity,
    grade_to_cycle,
    rank_entries,
    retrieve_context,
)


@pytest.mark.parametrize(
    ("grade", "cycle"),
    [
        ("CP", "cycle 2"),
        ("CE1", "cycle 2"),
        ("CE2", "cycle 2"),
        ("CM1", "cycle 3"),
        ("CM2", "cycle 3"),
        ("CE3", None),
    ],
)
def test_grade_to_cycle(grade, cycle):
    assert grade_to_cycle(grade) == cycle


def test_build_query_uses_subject_labels():
    assert build_query("math", "additions") == "mathématiques additions"
    assert build_query("reading", "") == "français"
    assert build_query("mixed", "les nombres") == "mathématiques français les nombres"


def test_cosine_similarity():
    assert cosine_similarity([1, 0], [1, 0]) == pytest.approx(1.0)
    assert cosine_similarity([1, 0], [0, 1]) == pytest.approx(0.0)
    assert cosine_similarity([], [1]) == 0.0
    assert cosine_similarity([1, 0], [1, 0, 0]) == 0.0


def test_rank_entries_orders_by_similarity():
    entries = [("a", [1, 0, 0]), ("b", [0, 1, 0]), ("c", [1, 1, 0])]
    assert rank_entries(entries, [1, 0, 0], top_k=2) == ["a", "c"]


def test_rank_entries_skips_empty_vectors():
    entries = [("a", []), ("b", [0, 1])]
    assert rank_entries(entries, [0, 1], top_k=5) == ["b"]


@pytest.mark.django_db
@override_settings(AI_RAG_ENABLED=True, AI_RAG_TOP_K=1)
def test_retrieve_context_returns_top_chunk(monkeypatch):
    document = CurriculumDocument.objects.create(
        source_url="https://example.com/c2.pdf", title="Cycle 2", cycle="cycle 2"
    )
    CurriculumChunk.objects.create(
        document=document,
        cycle="cycle 2",
        index=0,
        text="addition en CE1",
        embedding=[1, 0],
    )
    CurriculumChunk.objects.create(
        document=document,
        cycle="cycle 2",
        index=1,
        text="lecture en CE1",
        embedding=[0, 1],
    )

    monkeypatch.setattr(
        "apps.curriculum.services.retrieval.embed_texts",
        lambda texts: [[1, 0]],
    )
    context = retrieve_context(grade="CE1", subject="math", topic="addition")
    assert context == ["addition en CE1"]


@pytest.mark.django_db
@override_settings(AI_RAG_ENABLED=True)
def test_retrieve_context_empty_corpus(monkeypatch):
    monkeypatch.setattr(
        "apps.curriculum.services.retrieval.embed_texts",
        lambda texts: [[1, 0]],
    )
    assert retrieve_context(grade="CE1", subject="math", topic="addition") == []


@pytest.mark.django_db
@override_settings(AI_RAG_ENABLED=False)
def test_retrieve_context_disabled():
    assert retrieve_context(grade="CE1", subject="math", topic="addition") == []


@pytest.mark.django_db
@override_settings(AI_RAG_ENABLED=True)
def test_retrieve_context_embedding_failure_falls_back(monkeypatch):
    document = CurriculumDocument.objects.create(
        source_url="https://example.com/c2.pdf", title="Cycle 2", cycle="cycle 2"
    )
    CurriculumChunk.objects.create(
        document=document,
        cycle="cycle 2",
        index=0,
        text="addition",
        embedding=[1, 0],
    )

    def boom(texts):
        raise RuntimeError("embedding down")

    monkeypatch.setattr("apps.curriculum.services.retrieval.embed_texts", boom)
    assert retrieve_context(grade="CE1", subject="math", topic="addition") == []
