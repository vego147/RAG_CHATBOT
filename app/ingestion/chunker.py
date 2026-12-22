
from dataclasses import dataclass, field
from typing import Any
import hashlib
import re

from app.ingestion.loader import LoadedDocument

@dataclass
class ChunkConfig:
    chunk_size: int = 800
    chunk_overlap: int = 120
    min_chunk_size: int = 100

    def __post_init__(self):
        if self.chunk_size <= 0:
            raise ValueError("chunk_size must be positive")

        if self.chunk_overlap < 0:
            raise ValueError("chunk_overlap cannot be negative")

        if self.chunk_overlap >= self.chunk_size:
            raise ValueError(
                "chunk_overlap must be smaller than chunk_size"
            )

        if self.min_chunk_size <= 0:
            raise ValueError("min_chunk_size must be positive")


@dataclass
class DocumentChunk:
    chunk_id: str
    content: str
    source: str
    title: str
    chunk_index: int
    page_number: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

SEPARATORS = [
    "\n\n",   
    "\n",    
    ". ",     
    "? ",
    "! ",
    "; ",
    ", ",
    " ",     
]


def split_oversized_text(
    text: str,
    max_size: int,
) -> list[str]:
    """
    Recursively split text using increasingly
    smaller structural boundaries.

    If no separator can split the text, use
    a hard character split as a last resort.
    """

    text = text.strip()

    if not text:
        return []

    if len(text) <= max_size:
        return [text]

    for separator in SEPARATORS:

        if separator not in text:
            continue

        parts = text.split(separator)

        if len(parts) <= 1:
            continue

        result = []
        current = ""

        for part in parts:

            part = part.strip()

            if not part:
                continue

            if len(part) > max_size:

                if current:
                    result.append(current)
                    current = ""

                result.extend(
                    split_oversized_text(part, max_size)
                )
                continue

            candidate = (
                f"{current}{separator}{part}"
                if current
                else part
            )

            if len(candidate) <= max_size:
                current = candidate

            else:
                if current:
                    result.append(current)

                current = part

        if current:
            result.append(current)

        return result

    return [
        text[i:i + max_size].strip()
        for i in range(0, len(text), max_size)
        if text[i:i + max_size].strip()
    ]


def get_overlap(
    text: str,
    overlap_size: int,
) -> str:
    """
    Return the trailing context of the previous
    chunk without starting in the middle of a word.
    """

    if overlap_size <= 0:
        return ""

    if len(text) <= overlap_size:
        return text

    start = len(text) - overlap_size

    while start < len(text) and not text[start].isspace():
        start += 1

    return text[start:].strip()

def pack_chunks(
    pieces: list[str],
    config: ChunkConfig,
) -> list[str]:

    chunks = []
    current = ""

    for piece in pieces:

        piece = piece.strip()

        if not piece:
            continue

        candidate = (
            f"{current}\n\n{piece}"
            if current
            else piece
        )

        if len(candidate) <= config.chunk_size:
            current = candidate
            continue

        if current:
            chunks.append(current)

        overlap = get_overlap(
            current,
            config.chunk_overlap,
        ) if current else ""

        candidate = (
            f"{overlap}\n\n{piece}"
            if overlap
            else piece
        )

        if len(candidate) > config.chunk_size:

             current = piece
        else:
            current = candidate

    if current:
        chunks.append(current)

    return chunks


def chunk_document(
    document: LoadedDocument,
    config: ChunkConfig | None = None,
) -> list[DocumentChunk]:

    config = config or ChunkConfig()

    text = document.content.strip()

    if not text:
        return []

    paragraphs = re.split(r"\n\s*\n", text)

    pieces = []

    for paragraph in paragraphs:

        paragraph = paragraph.strip()

        if not paragraph:
            continue

        pieces.extend(
            split_oversized_text(
                paragraph,
                config.chunk_size,
            )
        )

    raw_chunks = pack_chunks(pieces, config)

    result = []

    for index, content in enumerate(raw_chunks):
        identity = (
            f"{document.source}|"
            f"{document.page_number}|"
            f"{index}|"
            f"{content}"
        )

        chunk_id = hashlib.sha256(
            identity.encode("utf-8")
        ).hexdigest()[:16]

        result.append(
            DocumentChunk(
                chunk_id=chunk_id,
                content=content,
                source=document.source,
                title=document.title,
                chunk_index=index,
                page_number=document.page_number,
                metadata=dict(document.metadata),
            )
        )

    return result


def chunk_documents(
    documents: list[LoadedDocument],
    config: ChunkConfig | None = None,
) -> list[DocumentChunk]:

    config = config or ChunkConfig()

    all_chunks = []

    for document in documents:

        chunks = chunk_document(
            document,
            config,
        )

        all_chunks.extend(chunks)

    return all_chunks
