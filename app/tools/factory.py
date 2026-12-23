
from app.tools.registry import ToolRegistry
from app.tools.analytics_handlers import build_analytics_handlers
from app.tools.knowledge_handlers import build_knowledge_handlers
from app.tools.quotation_handlers import build_quotation_handlers
from app.database.models import User


def build_tool_registry(db, user: User) -> ToolRegistry:
    registry = ToolRegistry()

    # Analytics: available to all authenticated roles.
    for name, handler in build_analytics_handlers(db, user).items():
        registry.register(name, handler)

    # Knowledge search: available to all authenticated roles.
    for name, handler in build_knowledge_handlers(db).items():
        registry.register(name, handler)

    # Quotations: available only to sales representatives and admins.
    for name, handler in build_quotation_handlers(db, user).items():
        registry.register(name, handler)

    return registry
