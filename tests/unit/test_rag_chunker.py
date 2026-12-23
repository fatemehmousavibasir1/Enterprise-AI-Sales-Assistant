
from datetime import date

import pytest

from app.ai.rag.loader import KnowledgeDocument
from app.ai.rag.chunker import (
    split_text,
    chunk_document,
    chunk_documents,
)


def create_document():
    return KnowledgeDocument(
        document_id="TEST-01",
        title="سند آزمایشی",
        content="این یک متن آزمایشی است. " * 100,
        valid_from=date(2025, 1, 1),
        valid_to=None,
        source_path="erp/knowledge/TEST-01.md",
    )


def test_split_text_respects_chunk_size():
    text = "الف " * 300

    chunks = split_text(
        text,
        chunk_size=100,
        overlap=10,
    )

    assert len(chunks) > 1
    assert all(len(chunk) <= 100 for chunk in chunks)


def test_split_text_empty_input():
    assert split_text("") == []
    assert split_text("   ") == []


def test_split_text_invalid_parameters():
    with pytest.raises(ValueError):
        split_text("test", chunk_size=0)

    with pytest.raises(ValueError):
        split_text("test", chunk_size=100, overlap=100)


def test_chunk_document_preserves_metadata():
    document = create_document()

    chunks = chunk_document(
        document,
        chunk_size=100,
        overlap=10,
    )

    assert len(chunks) > 1

    for chunk in chunks:
        assert chunk.document_id == "TEST-01"
        assert chunk.title == "سند آزمایشی"
        assert chunk.valid_from == date(2025, 1, 1)
        assert chunk.valid_to is None
        assert chunk.source_path == document.source_path


def test_chunk_ids_are_unique():
    document = create_document()

    chunks = chunk_document(
        document,
        chunk_size=100,
        overlap=10,
    )

    ids = [chunk.chunk_id for chunk in chunks]

    assert len(ids) == len(set(ids))


def test_chunk_documents_processes_all_documents():
    documents = [
        create_document(),
        KnowledgeDocument(
            document_id="TEST-02",
            title="سند دوم",
            content="متن دوم " * 100,
            valid_from=date(2026, 1, 1),
            valid_to=None,
            source_path="erp/knowledge/TEST-02.md",
        ),
    ]

    chunks = chunk_documents(
        documents,
        chunk_size=100,
        overlap=10,
    )

    document_ids = {chunk.document_id for chunk in chunks}

    assert document_ids == {"TEST-01", "TEST-02"}
