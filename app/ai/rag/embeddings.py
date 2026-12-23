
from typing import Any

import httpx

from app.core.config import settings


class EmbeddingError(Exception):
    """Raised when the embedding provider returns an invalid response."""


class OpenRouterEmbeddingClient:

    EXPECTED_DIMENSIONS = 3072

    def __init__(self) -> None:
        if not settings.openrouter_api_key:
            raise EmbeddingError(
                "OPENROUTER_API_KEY is not configured."
            )

        self.api_key = settings.openrouter_api_key
        self.base_url = settings.openrouter_base_url.rstrip("/")
        self.model = settings.openrouter_embedding_model

    def embed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:

        if not texts:
            return []

        if any(not text.strip() for text in texts):
            raise ValueError(
                "Embedding input cannot contain empty text."
            )

        payload = {
            "model": self.model,
            "input": texts,
            "encoding_format": "float",
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            with httpx.Client(timeout=90.0) as client:
                response = client.post(
                    f"{self.base_url}/embeddings",
                    headers=headers,
                    json=payload,
                )
                response.raise_for_status()

        except httpx.HTTPStatusError as exc:
            raise EmbeddingError(
                f"Embedding API returned HTTP "
                f"{exc.response.status_code}."
            ) from None

        except httpx.RequestError:
            raise EmbeddingError(
                "Could not connect to the embedding provider."
            ) from None

        try:
            result: dict[str, Any] = response.json()
            data = result["data"]

            if len(data) != len(texts):
                raise ValueError(
                    "Unexpected number of embeddings."
                )

            data = sorted(
                data,
                key=lambda item: item["index"],
            )

            embeddings = [
                item["embedding"] for item in data
            ]

            if any(
                not isinstance(vector, list)
                for vector in embeddings
            ):
                raise ValueError(
                    "Invalid embedding vector."
                )

            dimensions = {
                len(vector) for vector in embeddings
            }

            if len(dimensions) != 1:
                raise ValueError(
                    "Embedding dimensions are inconsistent."
                )

            if dimensions != {self.EXPECTED_DIMENSIONS}:
                raise ValueError(
                    f"Expected {self.EXPECTED_DIMENSIONS} "
                    f"dimensions, received {dimensions}."
                )

            if any(
                not all(
                    isinstance(value, (int, float))
                    for value in vector
                )
                for vector in embeddings
            ):
                raise ValueError(
                    "Embedding contains non-numeric values."
                )

            return embeddings

        except (KeyError, TypeError, ValueError) as exc:
            raise EmbeddingError(
                f"Invalid embedding API response: {exc}"
            ) from exc

    def embed_query(
        self,
        text: str,
    ) -> list[float]:

        if not text.strip():
            raise ValueError("Query cannot be empty.")

        return self.embed_documents([text])[0]
