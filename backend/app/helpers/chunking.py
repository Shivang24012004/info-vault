PARTS_PER_PAGE = 4


def split_into_equal_parts(text: str, parts: int = PARTS_PER_PAGE) -> list[str]:
    """Split text into `parts` contiguous slices of as-equal length as possible."""
    if parts < 1:
        raise ValueError("parts must be >= 1")

    content = text or ""
    length = len(content)
    chunks: list[str] = []
    for index in range(parts):
        start = (index * length) // parts
        end = ((index + 1) * length) // parts
        chunks.append(content[start:end])
    return chunks
