
import hashlib
import json
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.ai.rag.embeddings import OpenRouterEmbeddingClient
from app.ai.rag.loader import load_documents


EXPECTED_DIMENSIONS = 3072


def calculate_content_hash(content: str) -> str:
    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


def calculate_document_hash(document) -> str:
    payload = {
        "document_id": document.document_id,
        "title": document.title,
        "content": document.content,
        "valid_from": (
            document.valid_from.isoformat()
            if document.valid_from else None
        ),
        "valid_to": (
            document.valid_to.isoformat()
            if document.valid_to else None
        ),
        "source_path": document.source_path,
    }

    serialized = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def index_knowledge_documents(
    db: Session,
    knowledge_dir: Path | None = None,
) -> dict:
    """
    Force full re-embedding of all Markdown documents
    using the new 3072-dimensional embedding model.

    Old embeddings in the `embedding` column are preserved.
    New embeddings are stored in `embedding_gemini`.
    """

    documents = (
        load_documents()
        if knowledge_dir is None
        else load_documents(Path(knowledge_dir))
    )

    try:
        if not documents:
            raise ValueError(
                "No knowledge documents were found. "
                "Indexing was cancelled."
            )

        # Generate embeddings for ALL documents.
        embedding_client = OpenRouterEmbeddingClient()

        vectors = embedding_client.embed_documents(
            [document.content for document in documents]
        )

        if len(vectors) != len(documents):
            raise ValueError(
                "Embedding count does not match document count."
            )

        # Validate all vectors before writing anything.
        for document, vector in zip(documents, vectors):
            if len(vector) != EXPECTED_DIMENSIONS:
                raise ValueError(
                    f"Invalid embedding dimensions for "
                    f"{document.document_id}: {len(vector)}"
                )

        # Update database only after all embeddings succeed.
        current_document_ids = [
            document.document_id
            for document in documents
        ]

        db.execute(
            text("""
                UPDATE app.knowledge_documents
                SET is_active = FALSE,
                    updated_at = NOW()
                WHERE is_active = TRUE
                  AND NOT (
                      document_id = ANY(
                          CAST(:document_ids AS VARCHAR[])
                      )
                  )
            """),
            {"document_ids": current_document_ids},
        )

        for document, vector in zip(documents, vectors):
            db.execute(
                text("""
                    INSERT INTO app.knowledge_documents (
                        document_id,
                        title,
                        content,
                        valid_from,
                        valid_to,
                        source_path,
                        content_hash,
                        embedding_gemini,
                        is_active,
                        updated_at
                    )
                    VALUES (
                        :document_id,
                        :title,
                        :content,
                        :valid_from,
                        :valid_to,
                        :source_path,
                        :content_hash,
                        CAST(:embedding AS vector(3072)),
                        TRUE,
                        NOW()
                    )
                    ON CONFLICT (document_id)
                    DO UPDATE SET
                        title = EXCLUDED.title,
                        content = EXCLUDED.content,
                        valid_from = EXCLUDED.valid_from,
                        valid_to = EXCLUDED.valid_to,
                        source_path = EXCLUDED.source_path,
                        content_hash = EXCLUDED.content_hash,
                        embedding_gemini = EXCLUDED.embedding_gemini,
                        is_active = TRUE,
                        updated_at = NOW()
                """),
                {
                    "document_id": document.document_id,
                    "title": document.title,
                    "content": document.content,
                    "valid_from": document.valid_from,
                    "valid_to": document.valid_to,
                    "source_path": document.source_path,
                    "content_hash": calculate_document_hash(document),
                    "embedding": json.dumps(vector),
                },
            )

        db.commit()

        return {
            "total_documents": len(documents),
            "indexed": len(documents),
            "embedding_model": embedding_client.model,
            "embedding_dimensions": EXPECTED_DIMENSIONS,
            "status": "success",
        }

    except Exception:
        db.rollback()
        raise
