
from collections.abc import Callable
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError

from app.tools.schemas import (
    get_tool_definitions,
    get_tool_names,
)


ToolHandler = Callable[..., dict[str, Any]]


class ToolRegistryError(Exception):
    pass


class ToolRegistry:

    def __init__(self):
        self._handlers: dict[str, ToolHandler] = {}

        self._definitions = {
            item["function"]["name"]: item
            for item in get_tool_definitions()
        }

        self._validators = {}

        for name, definition in self._definitions.items():
            schema = definition["function"]["parameters"]

            Draft202012Validator.check_schema(schema)

            self._validators[name] = Draft202012Validator(
                schema,
                format_checker=FormatChecker(),
            )

    def register(
        self,
        name: str,
        handler: ToolHandler,
    ) -> None:

        if name not in self._definitions:
            raise ToolRegistryError(
                f"Tool '{name}' has no registered schema."
            )

        if name in self._handlers:
            raise ToolRegistryError(
                f"Tool '{name}' is already registered."
            )

        if not callable(handler):
            raise ToolRegistryError(
                "Tool handler must be callable."
            )

        self._handlers[name] = handler

    def get_handler(self, name: str) -> ToolHandler:

        if name not in self._definitions:
            raise ToolRegistryError(
                f"Unknown tool: {name}"
            )

        if name not in self._handlers:
            raise ToolRegistryError(
                f"Tool '{name}' has no handler."
            )

        return self._handlers[name]

    def get_definition(
        self,
        name: str,
    ) -> dict[str, Any]:

        if name not in self._definitions:
            raise ToolRegistryError(
                f"Unknown tool: {name}"
            )

        return self._definitions[name]

    def get_definitions(self) -> list[dict[str, Any]]:

        return [
            self._definitions[name]
            for name in self._handlers
        ]

    def get_registered_names(self) -> list[str]:
        return list(self._handlers.keys())

    def get_available_names(self) -> list[str]:
        return get_tool_names()


    def execute(
        self,
        name: str,
        arguments: dict[str, Any],
    ) -> dict[str, Any]:

        if not isinstance(arguments, dict):
            raise ToolRegistryError(
                "Tool arguments must be a JSON object."
            )

        handler = self.get_handler(name)
        validator = self._validators[name]

        # Normalize empty strings for nullable fields.
        normalized_arguments = arguments.copy()

        properties = (
            self._definitions[name]["function"]
            ["parameters"]["properties"]
        )

        for field_name, value in normalized_arguments.items():
            field_schema = properties.get(field_name, {})
            field_type = field_schema.get("type")

            if (
                isinstance(value, str)
                and value.strip().lower() in ("", "none", "null")
                and isinstance(field_type, list)
                and "null" in field_type
            ):
                normalized_arguments[field_name] = None


        errors = sorted(
            validator.iter_errors(normalized_arguments),
            key=lambda error: list(error.absolute_path),
        )

        if errors:
            details = "; ".join(
                error.message
                for error in errors
            )

            raise ToolRegistryError(
                f"Invalid arguments for tool '{name}': {details}"
            )

        try:
            result = handler(**normalized_arguments)

            if not isinstance(result, dict):
                raise TypeError(
                    "Tool handler must return a dictionary."
                )

            return result

        except ToolRegistryError:
            raise

        except Exception as exc:
            raise ToolRegistryError(
                f"Tool '{name}' execution failed: "
                f"{type(exc).__name__}"
            ) from exc
