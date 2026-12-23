
import pytest
from sqlalchemy import select

from app.database.connection import SessionLocal
from app.database.models import User
from app.tools.factory import build_tool_registry
from app.tools.registry import ToolRegistryError


ANALYTICS_AND_KNOWLEDGE_TOOLS = {
    "get_net_sales",
    "get_top_services",
    "get_overdue_balances",
    "get_active_customers",
    "compare_months",
    "get_customer_history",
    "search_knowledge",
}

QUOTATION_TOOLS = {
    "preview_quotation",
    "preview_void_quotation",
}


def get_user(db, username):
    user = db.scalar(
        select(User).where(User.username == username)
    )
    assert user is not None, f"User not found: {username}"
    return user


@pytest.mark.parametrize(
    "username, expected_tools",
    [
        ("sales_tehran", ANALYTICS_AND_KNOWLEDGE_TOOLS | QUOTATION_TOOLS),
        ("sales_isfahan", ANALYTICS_AND_KNOWLEDGE_TOOLS | QUOTATION_TOOLS),
        ("admin", ANALYTICS_AND_KNOWLEDGE_TOOLS | QUOTATION_TOOLS),
        ("analyst_tehran", ANALYTICS_AND_KNOWLEDGE_TOOLS),
    ],
)
def test_tool_registry_by_role(username, expected_tools):
    db = SessionLocal()
    try:
        user = get_user(db, username)
        registry = build_tool_registry(db, user)

        assert set(registry.get_registered_names()) == expected_tools

        exposed_tools = {
            item["function"]["name"]
            for item in registry.get_definitions()
        }
        assert exposed_tools == expected_tools
    finally:
        db.close()


def test_analyst_cannot_access_quotation_tools():
    db = SessionLocal()
    try:
        user = get_user(db, "analyst_tehran")
        registry = build_tool_registry(db, user)

        with pytest.raises(ToolRegistryError):
            registry.get_handler("preview_quotation")

        with pytest.raises(ToolRegistryError):
            registry.get_handler("preview_void_quotation")
    finally:
        db.close()


def test_sales_branch_scope():
    db = SessionLocal()
    try:
        user = get_user(db, "sales_tehran")
        registry = build_tool_registry(db, user)

        result = registry.execute(
            "get_net_sales",
            {
                "start_date": "2026-12-01",
                "end_date": "2026-12-31",
                "service_id": None,
            },
        )

        assert result["branch_scope"] == "تهران"
    finally:
        db.close()


def test_admin_branch_scope():
    db = SessionLocal()
    try:
        user = get_user(db, "admin")
        registry = build_tool_registry(db, user)

        result = registry.execute(
            "get_net_sales",
            {
                "start_date": "2026-12-01",
                "end_date": "2026-12-31",
                "service_id": None,
            },
        )

        assert result["branch_scope"] == "all"
    finally:
        db.close()
