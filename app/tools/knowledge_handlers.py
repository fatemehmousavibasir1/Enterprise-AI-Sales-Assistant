
from datetime import date

from app.ai.rag.answer_generator import RAGAnswerGenerator


def build_knowledge_handlers(db) -> dict:
    generator = RAGAnswerGenerator()

    def search_knowledge(
        question: str,
        as_of_date: str,
    ) -> dict:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("Question cannot be empty")

        try:
            reference_date = date.fromisoformat(as_of_date)
        except (TypeError, ValueError):
            raise ValueError(
                "as_of_date must use YYYY-MM-DD format"
            )

        result = generator.answer(
            db=db,
            question=question,
            as_of_date=reference_date,
            top_k=5,
        )

        return result

    return {
        "search_knowledge": search_knowledge,
    }
