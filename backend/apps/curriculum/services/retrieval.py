"""Retrieve curriculum passages relevant to a generation request."""

import logging
import math

from django.conf import settings

from apps.curriculum import selectors
from apps.curriculum.services.embedding import embed_texts
from config.tracing import service_span

logger = logging.getLogger(__name__)

GRADE_TO_CYCLE = {
    "CP": "cycle 2",
    "CE1": "cycle 2",
    "CE2": "cycle 2",
    "CM1": "cycle 3",
    "CM2": "cycle 3",
}

SUBJECT_LABELS = {
    "math": "mathématiques",
    "reading": "français",
    "mixed": "mathématiques français",
}


def grade_to_cycle(grade: str) -> str | None:
    """Map a school grade to its teaching cycle (None when unknown)."""
    return GRADE_TO_CYCLE.get(grade)


def build_query(subject: str, topic: str) -> str:
    """Build the retrieval query from the generation request."""
    subject_label = SUBJECT_LABELS.get(subject, subject)
    parts = [subject_label, topic] if topic else [subject_label]
    return " ".join(part for part in parts if part).strip()


def retrieve_context(
    *, grade: str, subject: str, topic: str, top_k: int | None = None
) -> list[str]:
    """Return the most relevant curriculum passages, or ``[]`` on any failure.

    Retrieval is best-effort: an empty corpus, an unknown grade, or an
    embedding error all degrade gracefully to ``[]`` so generation never
    blocks on RAG.
    """
    if not getattr(settings, "AI_RAG_ENABLED", True):
        return []
    cycle = grade_to_cycle(grade)
    if cycle is None:
        return []

    chunks = selectors.get_chunks_by_cycle(cycle)
    if not chunks:
        return []

    with service_span(
        "service.retrieve_context",
        attributes={
            "service.grade": grade,
            "service.cycle": cycle,
            "service.subject": subject,
            "service.topic": topic,
        },
    ) as span:
        try:
            query_vector = embed_texts([build_query(subject, topic)])[0]
        except Exception:
            logger.exception("RAG embedding failed; generating without context")
            return []

        limit = top_k or getattr(settings, "AI_RAG_TOP_K", 4)
        entries = [(chunk.text, chunk.embedding) for chunk in chunks]
        passages = rank_entries(entries, query_vector, limit)
        span.set_attribute("service.passages", len(passages))
        return passages


def rank_entries(
    entries: list[tuple[str, list[float]]], query_vector: list[float], top_k: int
) -> list[str]:
    """Return the ``top_k`` texts ranked by cosine similarity to ``query_vector``."""
    scored = [
        (text, cosine_similarity(vector, query_vector))
        for text, vector in entries
        if vector
    ]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    return [text for text, _ in scored[:top_k]]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity between two same-length vectors."""
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)
