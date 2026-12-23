
import httpx

from app.core.config import settings


class LLMError(Exception):
    """Raised when the language model request fails."""


class OpenRouterChatClient:

    def __init__(self):
        if not settings.openrouter_api_key:
            raise LLMError(
                "OPENROUTER_API_KEY is not configured."
            )

        self.api_key = settings.openrouter_api_key
        self.base_url = settings.openrouter_base_url.rstrip("/")
        self.model = settings.openrouter_chat_model

    def _request(self, payload: dict) -> dict:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            with httpx.Client(timeout=90.0) as client:
                response = client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )

                response.raise_for_status()
                data = response.json()

            choices = data.get("choices", [])

            if not choices:
                raise LLMError(
                    "The model returned no response choices."
                )

            message = choices[0].get("message")

            if not isinstance(message, dict):
                raise LLMError(
                    "The model returned an invalid message."
                )

            usage = data.get("usage") or {}

            return {
                "message": message,
                "model": data.get("model", self.model),
                "finish_reason": choices[0].get("finish_reason"),
                "message_keys": list(message.keys()),
                "usage": {
                    "prompt_tokens": usage.get("prompt_tokens"),
                    "completion_tokens": usage.get("completion_tokens"),
                    "total_tokens": usage.get("total_tokens"),
                },
            }

        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code

            raise LLMError(
                f"LLM provider returned HTTP {status_code}."
            ) from None

        except httpx.RequestError:
            raise LLMError(
                "Could not connect to the LLM provider."
            ) from None

        except ValueError:
            raise LLMError(
                "The LLM provider returned invalid JSON."
            ) from None

    def generate(
        self,
        messages: list[dict],
        temperature: float = 0.2,
        max_tokens: int = 1200,
    ) -> dict:

        if not messages:
            raise ValueError("Messages cannot be empty.")

        if not 0 <= temperature <= 2:
            raise ValueError("Temperature must be between 0 and 2.")

        if not 1 <= max_tokens <= 8192:
            raise ValueError("max_tokens must be between 1 and 8192.")

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        result = self._request(payload)
        content = result["message"].get("content")

        if not isinstance(content, str) or not content.strip():
            raise LLMError(
                "The model returned empty or unsupported content."
            )

        return {
            "content": content.strip(),
            "model": result["model"],
            "usage": result["usage"],
        }

    def generate_with_tools(
        self,
        messages: list[dict],
        tools: list[dict],
        temperature: float = 0.2,
        max_tokens: int = 1200,
        tool_choice: str = "auto",
    ) -> dict:

        if not messages:
            raise ValueError("Messages cannot be empty.")

        if not tools:
            raise ValueError("Tools cannot be empty.")

        if not 0 <= temperature <= 2:
            raise ValueError("Temperature must be between 0 and 2.")

        if not 1 <= max_tokens <= 8192:
            raise ValueError("max_tokens must be between 1 and 8192.")

        if tool_choice not in ("auto", "none", "required"):
            raise ValueError("Invalid tool_choice.")

        payload = {
            "model": self.model,
            "messages": messages,
            "tools": tools,
            "tool_choice": tool_choice,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        result = self._request(payload)
        message = result["message"]

        content = message.get("content")
        tool_calls = message.get("tool_calls", [])

        if content is not None and not isinstance(content, str):
            raise LLMError(
                "The model returned invalid content."
            )

        if not isinstance(tool_calls, list):
            raise LLMError(
                "The model returned invalid tool calls."
            )

        if not content and not tool_calls:
            raise LLMError(
                f"Empty model response. "
                f"finish_reason={result.get('finish_reason')}, "
                f"message_keys={result.get('message_keys')}, "
                f"usage={result.get('usage')}"
            )

        return {
            "content": content.strip() if content else None,
            "tool_calls": tool_calls,
            "model": result["model"],
            "usage": result["usage"],
        }
