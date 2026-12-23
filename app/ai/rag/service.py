
import hashlib
import json
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.ai.rag.embeddings import OpenRouterEmbeddingClient
from app.ai.rag.loader import load_documents


def calculate_content_hash(content: str) -> str:
    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


def calculate_document_hash(document) -> str:
    """
    Detect changes in all document metadata and content.
    """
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
    Index complete Markdown documents.

    Each file is one retrieval unit.
    No chunking or overlap is performed.

    Embeddings are recalculated only when document content changes.
    Metadata-only changes update the database without an API call.
    """

    if knowledge_dir is None:
        documents = load_documents()
    else:
        documents = load_documents(Path(knowledge_dir))

    try:
        existing_rows = db.execute(
            text("""
                SELECT
                    document_id,
                    content_hash,
                    content,
                    is_active
                FROM app.knowledge_documents
            """)
        ).mappings().all()

        existing = {
            row["document_id"]: row
            for row in existing_rows
        }

        current_document_ids = {
            document.document_id
            for document in documents
        }

        # Deactivate documents removed from the knowledge directory.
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
            {"document_ids": list(current_document_ids)},
        )

        new_documents = []
        metadata_updates = []
        unchanged_count = 0

        for document in documents:
            old = existing.get(document.document_id)

            if old is None:
                new_documents.append(document)
                continue

            new_hash = calculate_document_hash(document)
            old_content_hash = calculate_content_hash(
                old["content"]
            )
            new_content_hash = calculate_content_hash(
                document.content
            )

            if old["content_hash"] == new_hash and old["is_active"]:
                unchanged_count += 1
                continue

            if (
                old["is_active"]
                and old_content_hash == new_content_hash
            ):
                # Only metadata changed: reuse the existing embedding.
                metadata_updates.append(document)
            else:
                # New document, changed content, or reactivated document.
                new_documents.append(document)

        # Generate embeddings only for new/changed content.
        vectors = []

        if new_documents:
            embedding_client = OpenRouterEmbeddingClient()

            vectors = embedding_client.embed_documents(
                [document.content for document in new_documents]
            )

            if len(vectors) != len(new_documents):
                raise ValueError(
                    "Embedding count does not match document count."
                )

        indexed_count = 0

        for document, vector in zip(new_documents, vectors):
            if len(vector) != 4096:
                raise ValueError(
                    f"Invalid embedding dimensions for "
                    f"{document.document_id}: {len(vector)}"
                )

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
                        embedding,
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
                        CAST(:embedding AS vector(4096)),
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
                        embedding = EXCLUDED.embedding,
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

            indexed_count += 1

        # Update metadata without regenerating embeddings.
        metadata_updated_count = 0

        for document in metadata_updates:
            db.execute(
                text("""
                    UPDATE app.knowledge_documents
                    SET title = :title,
                        valid_from = :valid_from,
                        valid_to = :valid_to,
                        source_path = :source_path,
                        content_hash = :content_hash,
                        updated_at = NOW()
                    WHERE document_id = :document_id
                """),
                {
                    "document_id": document.document_id,
                    "title": document.title,
                    "valid_from": document.valid_from,
                    "valid_to": document.valid_to,
                    "source_path": document.source_path,
                    "content_hash": calculate_document_hash(document),
                },
            )

            metadata_updated_count += 1

        db.commit()

        return {
            "total_documents": len(documents),
            "indexed": indexed_count,
            "metadata_updated": metadata_updated_count,
            "unchanged": unchanged_count,
            "status": (
                "success"
                if indexed_count or metadata_updated_count
                else "up_to_date"
            ),
        }

    except Exception:
        db.rollback()
        raise
