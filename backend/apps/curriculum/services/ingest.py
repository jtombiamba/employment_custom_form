"""Ingest one curriculum source into the vector corpus."""

import io
import logging

import httpx
from pypdf import PdfReader

from apps.curriculum import repositories
from apps.curriculum.models import CurriculumDocument
from apps.curriculum.services.chunking import chunk_text
from apps.curriculum.services.embedding import embed_texts

logger = logging.getLogger(__name__)

EMBED_BATCH_SIZE = 20
_DOWNLOAD_TIMEOUT_SECONDS = 60.0


def ingest_source(
    *, source_url: str, title: str, cycle: str, discipline: str = ""
) -> int:
    """Download, parse, chunk, embed and store ``source_url``.

    Returns the number of chunks stored. Raises on failure after marking the
    document ``failed``.
    """
    document = repositories.upsert_document(
        source_url=source_url, title=title, cycle=cycle, discipline=discipline
    )
    try:
        pdf_bytes = _download(source_url)
        text = _extract_text(pdf_bytes)
        return ingest_text(document, text)
    except Exception as exc:
        logger.exception("curriculum ingest failed source=%s", source_url)
        repositories.mark_document(document, status="failed", error=str(exc))
        raise


def ingest_text(document: CurriculumDocument, text: str) -> int:
    """Chunk, embed and store ``text`` for ``document`` (idempotent)."""
    chunks = chunk_text(text)
    if not chunks:
        raise ValueError("no text extracted from document")

    repositories.clear_chunks(document)
    embeddings: list[list[float]] = []
    for start in range(0, len(chunks), EMBED_BATCH_SIZE):
        batch = chunks[start : start + EMBED_BATCH_SIZE]
        embeddings.extend(embed_texts(batch))

    repositories.bulk_create_chunks(document, list(zip(chunks, embeddings)))
    repositories.mark_document(document, status="parsed")
    return len(chunks)


def _download(url: str) -> bytes:
    response = httpx.get(url, follow_redirects=True, timeout=_DOWNLOAD_TIMEOUT_SECONDS)
    response.raise_for_status()
    return response.content


def _extract_text(pdf_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(pdf_bytes))
    return "\n".join(page.extract_text() or "" for page in reader.pages)
