
from datetime import date

from app.analytics import service as analytics_service
from app.database.models import User


def _parse_date(value: str, field_name: str) -> date:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be an ISO date")

    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError(
            f"{field_name} must use YYYY-MM-DD format"
        )


def build_analytics_handlers(db, user: User) -> dict:
    """
    Build report handlers bound to the authenticated user
    and the current database session.

    Branch is never accepted from LLM arguments.
    """

    if user.role not in {"admin", "sales", "analyst"}:
        raise PermissionError("Report access denied")

    branch = None if user.role == "admin" else user.branch

    if user.role != "admin" and not branch:
        raise PermissionError("User branch is not configured")

    def get_net_sales(
        start_date: str,
        end_date: str,
        service_id: int | None,
    ) -> dict:
        start = _parse_date(start_date, "start_date")
        end = _parse_date(end_date, "end_date")

        result = analytics_service.net_sales(
            db=db,
            start_date=start,
            end_date=end,
            branch=branch,
            service_id=service_id,
        )

        return {
            "net_sales_rial": result,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "service_id": service_id,
            "branch_scope": "all" if branch is None else branch,
        }

    def get_top_services(
        start_date: str,
        end_date: str,
    ) -> dict:
        start = _parse_date(start_date, "start_date")
        end = _parse_date(end_date, "end_date")

        result = analytics_service.top_services(
            db=db,
            start_date=start,
            end_date=end,
            branch=branch,
        )

        return {
            "items": result,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "branch_scope": "all" if branch is None else branch,
        }

    def get_overdue_balances(report_date: str) -> dict:
        as_of = _parse_date(report_date, "report_date")

        result = analytics_service.overdue_customer_balances(
            db=db,
            report_date=as_of,
            branch=branch,
        )

        return {
            "items": result,
            "report_date": as_of.isoformat(),
            "customer_count": len(result),
            "branch_scope": "all" if branch is None else branch,
        }

    def get_active_customers(report_date: str) -> dict:
        as_of = _parse_date(report_date, "report_date")

        result = analytics_service.active_customer_count(
            db=db,
            report_date=as_of,
            branch=branch,
        )

        return {
            "active_customer_count": result,
            "report_date": as_of.isoformat(),
            "window_days": 90,
            "branch_scope": "all" if branch is None else branch,
        }

    def compare_months(
        first_month: str,
        second_month: str,
    ) -> dict:
        first = _parse_date(first_month, "first_month")
        second = _parse_date(second_month, "second_month")

        result = analytics_service.compare_months(
            db=db,
            first_month=first,
            second_month=second,
            branch=branch,
        )

        return result

    def get_customer_history(
        customer_id: int,
        start_date: str,
        end_date: str,
    ) -> dict:
        if not isinstance(customer_id, int) or customer_id <= 0:
            raise ValueError("customer_id must be a positive integer")

        start = _parse_date(start_date, "start_date")
        end = _parse_date(end_date, "end_date")

        result = analytics_service.customer_purchase_history(
            db=db,
            customer_id=customer_id,
            start_date=start,
            end_date=end,
            branch=branch,
        )

        return {
            "customer_id": customer_id,
            "items": result,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "branch_scope": "all" if branch is None else branch,
        }

    return {
        "get_net_sales": get_net_sales,
        "get_top_services": get_top_services,
        "get_overdue_balances": get_overdue_balances,
        "get_active_customers": get_active_customers,
        "compare_months": compare_months,
        "get_customer_history": get_customer_history,
    }
