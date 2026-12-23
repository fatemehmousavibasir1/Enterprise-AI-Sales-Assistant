
from typing import Any


def function_tool(
    name: str,
    description: str,
    properties: dict[str, Any],
    required: list[str],
) -> dict[str, Any]:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": False,
            },
            "strict": True,
        },
    }


DATE_SCHEMA = {
    "type": "string",
    "format": "date",
    "description": "Valid date in ISO format: YYYY-MM-DD",
}

MONTH_SCHEMA = {
    "type": "string",
    "pattern": r"^\d{4}-(0[1-9]|1[0-2])$",
    "description": "Month in YYYY-MM format.",
}

POSITIVE_INTEGER_SCHEMA = {
    "type": "integer",
    "minimum": 1,
}

DISCOUNT_SCHEMA = {
    "type": "integer",
    "minimum": 0,
    "maximum": 100,
}


TOOL_DEFINITIONS = [
    function_tool(
        name="search_knowledge",
        description=(
            "Search valid company knowledge documents and policies "
            "using RAG. Use this for business rules, policies, "
            "definitions, and procedural questions."
        ),
        properties={
            "question": {"type": "string"},
            "as_of_date": DATE_SCHEMA,
        },
        required=["question", "as_of_date"],
    ),

    function_tool(
        name="get_net_sales",
        description=(
            "Calculate net sales for the authenticated user's "
            "permitted branch and a requested date range."
        ),
        properties={
            "start_date": DATE_SCHEMA,
            "end_date": DATE_SCHEMA,
            "service_id": {
                "type": ["integer", "null"],
                "minimum": 1,
                "description": "Optional positive service ID or null.",
            },
        },
        required=["start_date", "end_date", "service_id"],
    ),

    function_tool(
        name="get_top_services",
        description="Return the highest-selling services for a date range.",
        properties={
            "start_date": DATE_SCHEMA,
            "end_date": DATE_SCHEMA,
        },
        required=["start_date", "end_date"],
    ),

    function_tool(
        name="get_overdue_balances",
        description="Retrieve overdue customer balances for a report date.",
        properties={"report_date": DATE_SCHEMA},
        required=["report_date"],
    ),

    function_tool(
        name="get_active_customers",
        description="Count active customers for a report date.",
        properties={"report_date": DATE_SCHEMA},
        required=["report_date"],
    ),

    function_tool(
        name="compare_months",
        description="Compare net sales between two months.",
        properties={
            "first_month": MONTH_SCHEMA,
            "second_month": MONTH_SCHEMA,
        },
        required=["first_month", "second_month"],
    ),

    function_tool(
        name="get_customer_history",
        description="Retrieve a customer's purchase history.",
        properties={
            "customer_id": POSITIVE_INTEGER_SCHEMA,
            "start_date": DATE_SCHEMA,
            "end_date": DATE_SCHEMA,
        },
        required=["customer_id", "start_date", "end_date"],
    ),

    function_tool(
        name="preview_quotation",
        description=(
            "Calculate and display a quotation preview. "
            "This tool does not create a quotation. "
            "Explicit user approval is required before creation."
        ),
        properties={
            "customer_id": POSITIVE_INTEGER_SCHEMA,
            "service_id": POSITIVE_INTEGER_SCHEMA,
            "quantity": POSITIVE_INTEGER_SCHEMA,
            "requested_discount_pct": DISCOUNT_SCHEMA,
        },
        required=[
            "customer_id",
            "service_id",
            "quantity",
            "requested_discount_pct",
        ],
    ),

    function_tool(
        name="preview_void_quotation",
        description=(
            "Display an existing quotation before cancellation. "
            "This tool does not cancel or modify the quotation."
        ),
        properties={
            "quotation_id": {
                "type": "string",
                "minLength": 1,
                "description": "Quotation UUID.",
            },
        },
        required=["quotation_id"],
    ),
]


def get_tool_definitions() -> list[dict[str, Any]]:
    return TOOL_DEFINITIONS.copy()


def get_tool_names() -> list[str]:
    return [
        item["function"]["name"]
        for item in TOOL_DEFINITIONS
    ]
