
from datetime import date

from app.ai.rag.answer_generator import RAGAnswerGenerator
from app.database.connection import SessionLocal


def main():
    db = SessionLocal()

    try:
        generator = RAGAnswerGenerator()

        question = (
            "حداکثر تخفیف مجاز برای مشتری طلایی و مشتری عادی "
            "در تاریخ ۳۱ دسامبر ۲۰۲۶ چقدر است؟"
        )

        result = generator.answer(
            db=db,
            question=question,
            as_of_date=date(2026, 12, 31),
            top_k=5,
        )

        print("\nRAG Answer Test")
        print("================")
        print("Question:", question)

        print("\nAnswer:")
        print(result["answer"])

        print("\nSources:")
        for source in result["sources"]:
            print(
                f"- {source['document_id']} | "
                f"{source['title']} | "
                f"Similarity: {source['similarity']:.4f}"
            )

        print("\nRetrieved Count:")
        print(result["retrieved_count"])

        print("\nModel:")
        print(result["model"])

        print("\nUsage:")
        print(result["usage"])

        print("\nSource Validation:")
        print(result["source_validation"])

        assert result["source_validation"]["is_valid"] is True
        assert result["source_validation"]["invalid_sources"] == []
        assert "SAL-02" in result["source_validation"]["valid_sources"]

        print("\nAll source validation checks passed.")

    finally:
        db.close()


if __name__ == "__main__":
    main()
