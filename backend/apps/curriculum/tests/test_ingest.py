import io

import pytest
from pypdf import PdfWriter

from apps.curriculum.models import CurriculumDocument
from apps.curriculum.services.chunking import chunk_text
from apps.curriculum.services.ingest import _extract_text, ingest_source, ingest_text


@pytest.mark.django_db
def test_ingest_text_chunks_embeds_and_stores(monkeypatch):
    document = CurriculumDocument.objects.create(
        source_url="https://example.com/doc.pdf",
        title="Doc",
        cycle="cycle 2",
        discipline="mathématiques",
    )
    full_text = " ".join(["mot"] * 300)
    expected = chunk_text(full_text)

    monkeypatch.setattr(
        "apps.curriculum.services.ingest.embed_texts",
        lambda batch: [[0.5] for _ in batch],
    )

    count = ingest_text(document, full_text)

    assert count == len(expected)
    chunks = list(document.chunks.all().order_by("index"))
    assert [chunk.text for chunk in chunks] == expected
    assert all(chunk.embedding == [0.5] for chunk in chunks)
    assert all(chunk.cycle == "cycle 2" for chunk in chunks)
    assert all(chunk.discipline == "mathématiques" for chunk in chunks)
    document.refresh_from_db()
    assert document.status == "parsed"


@pytest.mark.django_db
def test_ingest_text_raises_on_empty_text(monkeypatch):
    document = CurriculumDocument.objects.create(
        source_url="https://example.com/doc.pdf",
        title="Doc",
        cycle="cycle 2",
        discipline="mathématiques",
    )
    with pytest.raises(ValueError):
        ingest_text(document, "   ")


@pytest.mark.django_db
def test_ingest_source_failure_marks_document_failed(monkeypatch):
    def boom(url):
        raise RuntimeError("network down")

    monkeypatch.setattr("apps.curriculum.services.ingest._download", boom)

    with pytest.raises(RuntimeError):
        ingest_source(
            source_url="https://example.com/broken.pdf",
            title="Broken",
            cycle="cycle 2",
        )

    document = CurriculumDocument.objects.get(
        source_url="https://example.com/broken.pdf"
    )
    assert document.status == "failed"
    assert "network down" in document.error


def test_extract_text_from_pdf_bytes():
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = io.BytesIO()
    writer.write(buffer)
    # A blank page has no text; extraction must not crash.
    assert _extract_text(buffer.getvalue()) == ""
