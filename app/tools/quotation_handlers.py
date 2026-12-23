
from app.quotations.service import (
    calculate_quote,
    create_request_hash,
)
from app.quotations.void_service import get_void_preview
from app.database.models import User


def build_quotation_handlers(db, user: User) -> dict:
    if user.role not in {"admin", "sales"}:
        return {}

    def preview_quotation(
        customer_id: int,
        service_id: int,
        quantity: int,
        requested_discount_pct: int = 0,
    ) -> dict:
        if customer_id <= 0:
            raise ValueError("Invalid customer_id")

        if service_id <= 0:
            raise ValueError("Invalid service_id")

        if quantity <= 0:
            raise ValueError("Quantity must be positive")

        if requested_discount_pct < 0:
            raise ValueError("Discount cannot be negative")

        preview = calculate_quote(
            db=db,
            user=user,
            customer_id=customer_id,
            service_id=service_id,
            quantity=quantity,
            requested_discount_pct=requested_discount_pct,
        )

        return {
            "preview": preview,
            "request_hash": create_request_hash(preview),
            "confirmation_required": True,
            "created": False,
        }

    def preview_void_quotation(
        quotation_id: str,
    ) -> dict:
        result = get_void_preview(
            db=db,
            user=user,
            quotation_id=quotation_id,
        )

        return result

    return {
        "preview_quotation": preview_quotation,
        "preview_void_quotation": preview_void_quotation,
    }