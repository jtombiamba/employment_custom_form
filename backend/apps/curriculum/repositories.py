"""Write-side persistence helpers for the curriculum corpus.

Queries that only read belong in :mod:`apps.curriculum.selectors`; this module
holds the writes so services never touch the ORM directly.
"""

from apps.curriculum.models import CurriculumChunk, CurriculumDocument


def upsert_document(
    *,
    source_url: str,
    title: str,
    cycle: str,
    discipline: str = "",
    texte_officiel: str = "",
    status: str = "pending",
) -> CurriculumDocument:
    """Create or reset the document record for ``source_url``."""
    document, _ = CurriculumDocument.objects.update_or_create(
        source_url=source_url,
        defaults={
            "title": title,
            "cycle": cycle,
            "discipline": discipline,
            "texte_officiel": texte_officiel,
            "status": status,
            "error": "",
        },
    )
    return document


def clear_chunks(document: CurriculumDocument) -> int:
    """Delete every chunk of ``document`` (idempotent re-ingest)."""
    return CurriculumChunk.objects.filter(document=document).delete()[0]


def bulk_create_chunks(
    document: CurriculumDocument, entries: list[tuple[str, list[float]]]
) -> list[CurriculumChunk]:
    """Store ``(text, embedding)`` pairs as indexed chunks of ``document``."""
    instances = [
        CurriculumChunk(
            document=document,
            cycle=document.cycle,
            discipline=document.discipline,
            index=index,
            text=text,
            embedding=embedding,
        )
        for index, (text, embedding) in enumerate(entries)
    ]
    return CurriculumChunk.objects.bulk_create(instances)


def mark_document(
    document: CurriculumDocument, *, status: str, error: str = ""
) -> None:
    """Update the ingestion status of ``document``."""
    CurriculumDocument.objects.filter(id=document.id).update(status=status, error=error)
