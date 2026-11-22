from llama_index.core.node_parser import SentenceSplitter

CHUNK_SIZE = 512
CHUNK_OVERLAP = 64

_splitter = SentenceSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
)


def split_into_equal_parts(text: str, parts: int | None = None) -> list[str]:
    """Split page text with LlamaIndex SentenceSplitter (parts ignored)."""
    content = (text or "").strip()
    if not content:
        return []
    return [chunk.strip() for chunk in _splitter.split_text(content) if chunk.strip()]
