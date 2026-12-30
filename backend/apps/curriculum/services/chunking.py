"""Text chunking for the curriculum corpus (pure helpers, no DB)."""

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50


def chunk_text(
    text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP
) -> list[str]:
    """Split ``text`` into overlapping fixed-size passages.

    Whitespace is normalized so chunk boundaries never depend on the source
    layout. Each chunk is at most ``size`` characters and shares ``overlap``
    characters with the previous one.
    """
    normalized = " ".join(text.split())
    if not normalized:
        return []
    if size <= overlap:
        raise ValueError("chunk size must be greater than overlap")

    chunks: list[str] = []
    step = size - overlap
    for start in range(0, len(normalized), step):
        chunk = normalized[start : start + size].strip()
        if not chunk:
            continue
        chunks.append(chunk)
        if start + size >= len(normalized):
            break
    return chunks
