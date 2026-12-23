
from app.ai.rag.service import index_knowledge_documents
from app.database.connection import SessionLocal


def main():
    db = SessionLocal()

    try:
        result = index_knowledge_documents(db)

        print("\nKnowledge Indexing Result")
        print("=========================")
        print(f"Status: {result['status']}")
        print(f"Total documents: {result['total_documents']}")
        print(f"New or updated embeddings: {result['indexed']}")
        print(f"Metadata-only updates: {result['metadata_updated']}")
        print(f"Unchanged documents: {result['unchanged']}")

    except Exception as exc:
        print(f"Indexing failed: {type(exc).__name__}: {exc}")
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
