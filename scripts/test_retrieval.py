
from datetime import date

from app.ai.rag.retriever import KnowledgeRetriever
from app.database.connection import SessionLocal


def main():
    db = SessionLocal()

    try:
        retriever = KnowledgeRetriever()

        query = "حداکثر تخفیف مجاز برای مشتری طلایی چقدر است؟"

        results = retriever.search(
            db=db,
            query=query,
            as_of_date=date(2026, 12, 31),
            top_k=5,
        )

        print("\nSemantic Search Results")
        print("=======================")
        print(f"Query: {query}")
        print(f"Retrieved documents: {len(results)}")

        for index, document in enumerate(results, start=1):
            print(f"\n{index}. {document['document_id']}")
            print(f"Title: {document['title']}")
            print(f"Similarity: {document['similarity']:.4f}")
            print(
                f"Validity: {document['valid_from']} "
                f"to {document['valid_to']}"
            )
            print(f"Content: {document['content'][:300]}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
