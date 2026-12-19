"""Read-only DB query helpers for the curriculum corpus."""

from apps.curriculum.models import CurriculumChunk, CurriculumDocument


def get_document(source_url: str) -> CurriculumDocument | None:
    """Return the document for ``source_url``, if any."""
    return CurriculumDocument.objects.filter(source_url=source_url).first()


def get_chunks_by_cycle(cycle: str) -> list[CurriculumChunk]:
    """Return every chunk of ``cycle`` (text + embedding only)."""
    return list(CurriculumChunk.objects.filter(cycle=cycle).only("text", "embedding"))


def get_chunks_for_document(document: CurriculumDocument) -> list[CurriculumChunk]:
    """Return a document's chunks in index order."""
    return list(document.chunks.all().order_by("index"))


def corpus_size(cycle: str | None = None) -> int:
    """Return the number of stored chunks, optionally for a single cycle."""
    queryset = CurriculumChunk.objects.all()
    if cycle:
        queryset = queryset.filter(cycle=cycle)
    return queryset.count()
