
from app.ai.llm.client import OpenRouterChatClient


def main():
    client = OpenRouterChatClient()

    result = client.generate(
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a helpful Persian business assistant. "
                    "Answer in Persian. "
                    "Keep answers concise and accurate."
                ),
            },
            {
                "role": "user",
                "content": "سلام. در یک جمله بگو RAG چیست؟",
            },
        ],
        temperature=0.2,
        max_tokens=1200,
    )

    print("\nChat Model Test")
    print("================")
    print("Model:", result["model"])
    print("Answer:", result["content"])
    print("Usage:", result["usage"])


if __name__ == "__main__":
    main()
