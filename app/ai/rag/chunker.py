
from dataclasses import dataclass

from app.ai.rag.loader import KnowledgeDocument


@dataclass(frozen=True)
class DocumentChunk:
    chunk_id: str
    document_id: str
    title: str
    content: str
    valid_from: object
    valid_to: object
    source_path: str
    chunk_index: int


def split_text(
    text: str,
    chunk_size: int = 450,
    overlap: int = 50,
) -> list[str]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    if overlap < 0:
        raise ValueError("overlap cannot be negative")

    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    text = text.strip()

    if not text:
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        if end < len(text):
            boundary = text.rfind(" ", start, end)

            if boundary > start + chunk_size // 2:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - overlap

    return chunks


def chunk_document(
    document: KnowledgeDocument,
    chunk_size: int = 450,
    overlap: int = 50,
) -> list[DocumentChunk]:

    parts = split_text(
        document.content,
        chunk_size=chunk_size,
        overlap=overlap,
    )

    return [
        DocumentChunk(
            chunk_id=f"{document.document_id}-{index:04d}",
            document_id=document.document_id,
            title=document.title,
            content=part,
            valid_from=document.valid_from,
            valid_to=document.valid_to,
            source_path=document.source_path,
            chunk_index=index,
        )
        for index, part in enumerate(parts)
    ]


def chunk_documents(
    documents: list[KnowledgeDocument],
    chunk_size: int = 450,
    overlap: int = 50,
) -> list[DocumentChunk]:

    chunks = []

    for document in documents:
        chunks.extend(
            chunk_document(
                document,
                chunk_size=chunk_size,
                overlap=overlap,
            )
        )

    return chunks
