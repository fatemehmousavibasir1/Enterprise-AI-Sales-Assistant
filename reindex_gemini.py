
import json
import sys

from sqlalchemy import text

from app.ai.rag.embeddings import OpenRouterEmbeddingClient
from app.ai.rag.service import calculate_document_hash
from app.ai.rag.loader import load_documents
from app.database.connection import SessionLocal, engine


EXPECTED_DIMENSIONS = 3072


def main():
    db = SessionLocal()

    try:
        print("Loading Markdown documents...")

        documents = load_documents()

        if not documents:
            raise RuntimeError("No documents found.")

        print(f"Found {len(documents)} documents.")

        print("\nInitializing embedding client...")

        client = OpenRouterEmbeddingClient()

        print(f"Model: {client.model}")
        print("Generating embeddings...")

        vectors = client.embed_documents(
            [doc.content for doc in documents]
        )

        if len(vectors) != len(documents):
            raise RuntimeError(
                "Embedding count does not match document count."
            )

        for doc, vector in zip(documents, vectors):
            if len(vector) != EXPECTED_DIMENSIONS:
                raise RuntimeError(
                    f"Invalid dimensions for {doc.document_id}: "
                    f"{len(vector)}"
                )

        print(
            f"Successfully generated "
            f"{len(vectors)} embeddings."
        )

        print("\nUpdating database...")

        current_ids = [
            doc.document_id for doc in documents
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
            {"document_ids": current_ids},
        )

        for doc, vector in zip(documents, vectors):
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
                    "document_id": doc.document_id,
                    "title": doc.title,
                    "content": doc.content,
                    "valid_from": doc.valid_from,
                    "valid_to": doc.valid_to,
                    "source_path": doc.source_path,
                    "content_hash": calculate_document_hash(doc),
                    "embedding": json.dumps(vector),
                },
            )

        db.commit()

        print("\nRe-indexing completed successfully.")

        print("\nVerifying database...")

        result = db.execute(
            text("""
                SELECT
                    COUNT(*) AS total,
                    COUNT(embedding_gemini) AS embedded,
                    COUNT(*) FILTER (
                        WHERE embedding_gemini IS NOT NULL
                          AND vector_dims(embedding_gemini) = 3072
                    ) AS valid_dimensions,
                    COUNT(*) FILTER (
                        WHERE is_active = TRUE
                    ) AS active
                FROM app.knowledge_documents
            """)
        ).mappings().one()

        print(f"Total documents: {result['total']}")
        print(f"New embeddings: {result['embedded']}")
        print(f"Valid dimensions: {result['valid_dimensions']}")
        print(f"Active documents: {result['active']}")

        if (
            result["embedded"] != len(documents)
            or result["valid_dimensions"] != len(documents)
        ):
            raise RuntimeError(
                "Database verification failed."
            )

    except Exception as exc:
        db.rollback()
        print(f"\nERROR: {exc}")
        sys.exit(1)

    finally:
        db.close()
        engine.dispose()


if __name__ == "__main__":
    main()
