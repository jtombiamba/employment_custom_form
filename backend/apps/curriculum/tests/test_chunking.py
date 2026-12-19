import pytest

from apps.curriculum.services.chunking import chunk_text


def test_empty_text_returns_no_chunks():
    assert chunk_text("") == []
    assert chunk_text("   \n  ") == []


def test_short_text_is_a_single_chunk():
    assert chunk_text("Les additions") == ["Les additions"]


def test_long_text_is_split_into_bounded_chunks():
    text = "mot " * 500  # 2000 chars
    chunks = chunk_text(text, size=500, overlap=50)
    assert len(chunks) > 1
    assert all(len(chunk) <= 500 for chunk in chunks)
    assert "".join(chunks).strip().startswith("mot mot")


def test_chunks_overlap():
    text = " ".join(f"mot{i}" for i in range(100))
    size, overlap = 100, 20
    chunks = chunk_text(text, size=size, overlap=overlap)
    assert len(chunks) >= 2
    # consecutive chunks share the tail of the previous one (character overlap)
    assert chunks[0][-overlap:] == chunks[1][:overlap]


def test_invalid_size_raises():
    with pytest.raises(ValueError):
        chunk_text("abc", size=10, overlap=10)
