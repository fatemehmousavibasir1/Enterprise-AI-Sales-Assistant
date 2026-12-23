
from datetime import date

from app.ai.rag.loader import (
    load_documents,
    parse_date,
    parse_heading,
)


def test_load_all_knowledge_documents():
    documents = load_documents()

    assert len(documents) == 7

    document_ids = {
        document.document_id for document in documents
    }

    assert document_ids == {
        "CRM-01",
        "FIN-01",
        "FIN-02",
        "OPS-01",
        "OPS-02",
        "SAL-01",
        "SAL-02",
    }


def test_persian_date_parsing():
    result = parse_date("۲۰۲۶/۰۱/۰۱")

    assert result == date(2026, 1, 1)


def test_parse_document_heading():
    document_id, title, valid_from, valid_to = parse_heading(
        "# CRM-01 | مشتری فعال | معتبر از ۲۰۲۵/۰۱/۰۱"
    )

    assert document_id == "CRM-01"
    assert title == "مشتری فعال"
    assert valid_from == date(2025, 1, 1)
    assert valid_to is None


def test_document_content_is_preserved():
    documents = load_documents()

    crm_document = next(
        document
        for document in documents
        if document.document_id == "CRM-01"
    )

    assert "مشتری فعال" in crm_document.content
    assert "۹۰ روزه" in crm_document.content


def test_document_source_path():
    documents = load_documents()

    assert all(
        document.source_path.startswith("erp/knowledge/")
        for document in documents
    )
