
from datetime import date

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.ai.rag.embeddings import OpenRouterEmbeddingClient


EXPECTED_DIMENSIONS = 3072


class KnowledgeRetriever:

    def __init__(self):
        self.embedding_client = OpenRouterEmbeddingClient()

    def search(
        self,
        db: Session,
        query: str,
        as_of_date: date,
        top_k: int = 5,
    ) -> list[dict]:
        """
        Semantic search using Gemini 3072-dimensional embeddings.

        Only active documents valid on as_of_date are retrieved.
        Each document has one embedding; no chunking is used.
        """

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if top_k < 1 or top_k > 20:
            raise ValueError("top_k must be between 1 and 20.")

        query_vector = self.embedding_client.embed_query(query)

        if len(query_vector) != EXPECTED_DIMENSIONS:
            raise ValueError(
                f"Expected {EXPECTED_DIMENSIONS} dimensions, "
                f"received {len(query_vector)}."
            )

        result = db.execute(
            text("""
                SELECT
                    document_id,
                    title,
                    content,
                    valid_from,
                    valid_to,
                    source_path,
                    1 - (
                        embedding_gemini
                        <=> CAST(:query_vector AS vector(3072))
                    ) AS similarity
                FROM app.knowledge_documents
                WHERE is_active = TRUE
                  AND embedding_gemini IS NOT NULL
                  AND (
                      valid_from IS NULL
                      OR valid_from <= :as_of_date
                  )
                  AND (
                      valid_to IS NULL
                      OR valid_to >= :as_of_date
                  )
                ORDER BY
                    embedding_gemini
                    <=> CAST(:query_vector AS vector(3072))
                LIMIT :top_k
            """),
            {
                "query_vector": str(query_vector),
                "as_of_date": as_of_date,
                "top_k": top_k,
            },
        ).mappings().all()

        return [
            {
                "document_id": row["document_id"],
                "title": row["title"],
                "content": row["content"],
                "valid_from": row["valid_from"],
                "valid_to": row["valid_to"],
                "source_path": row["source_path"],
                "similarity": float(row["similarity"]),
            }
            for row in result
        ]
