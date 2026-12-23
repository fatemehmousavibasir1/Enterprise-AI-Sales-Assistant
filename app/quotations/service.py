
import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.database.models import (
    User,
    Quotation,
    QuotationEvent,
    QuotationConfirmation,
)


def calculate_quote(
    db: Session,
    user: User,
    customer_id: int,
    service_id: int,
    quantity: int,
    requested_discount_pct: int = 0,
) -> dict:
    """Calculate a quotation preview without creating a record."""

    if quantity <= 0:
        raise ValueError("Quantity must be a positive integer.")

    if requested_discount_pct < 0:
        raise ValueError("Discount cannot be negative.")

    customer = db.execute(
        text("""
            SELECT id, name, branch, tier
            FROM source.customers
            WHERE id = :customer_id
        """),
        {"customer_id": customer_id},
    ).mappings().one_or_none()

    if customer is None:
        raise ValueError("Customer not found.")

    if user.role != "admin" and customer["branch"] != user.branch:
        raise PermissionError("Customer belongs to another branch.")

    service = db.execute(
        text("""
            SELECT id, name, unit, price_rial, active
            FROM source.services
            WHERE id = :service_id
        """),
        {"service_id": service_id},
    ).mappings().one_or_none()

    if service is None:
        raise ValueError("Service not found.")

    if not service["active"]:
        raise ValueError("This service is inactive.")

    # Service units are stored in Persian in the source database.
    if service["unit"] == "کاربر در ماه":
        quantity_description = "تعداد کاربران ضربدر تعداد ماه‌ها"
    else:
        quantity_description = "تعداد واحدهای خدمت"

    discount_cap = 10 if customer["tier"] == "gold" else 5

    if requested_discount_pct > discount_cap:
        raise ValueError(
            f"Maximum allowed discount for this customer is "
            f"{discount_cap}%. Please request the allowed discount."
        )

    unit_price = int(service["price_rial"])
    subtotal = Decimal(unit_price * quantity)

    discount_amount = (
        subtotal * Decimal(requested_discount_pct) / Decimal(100)
    ).quantize(Decimal("1"), rounding=ROUND_HALF_UP)

    total = int(subtotal - discount_amount)

    return {
        "customer_id": customer["id"],
        "customer_name": customer["name"],
        "branch": customer["branch"],
        "customer_tier": customer["tier"],
        "service_id": service["id"],
        "service_name": service["name"],
        "service_unit": service["unit"],
        "quantity": quantity,
        "quantity_description": quantity_description,
        "unit_price_rial": unit_price,
        "discount_pct": requested_discount_pct,
        "discount_cap_pct": discount_cap,
        "subtotal_rial": int(subtotal),
        "discount_rial": int(discount_amount),
        "total_rial": total,
    }


def create_request_hash(preview: dict) -> str:
    """Generate a stable hash for the exact quotation details."""

    serialized = json.dumps(
        preview,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def create_quotation(
    db: Session,
    user: User,
    customer_id: int,
    service_id: int,
    quantity: int,
    requested_discount_pct: int,
    request_hash: str,
    idempotency_key: str,
) -> dict:
    """
    Create a quotation after explicit confirmation.

    The confirmation row is locked first to serialize concurrent
    requests using the same idempotency key.

    This function must be committed by the API endpoint.
    """

    # 1. Lock the confirmation row first.
    confirmation = db.scalar(
        select(QuotationConfirmation)
        .where(
            QuotationConfirmation.user_id == user.id,
            QuotationConfirmation.operation == "create",
            QuotationConfirmation.idempotency_key == idempotency_key,
        )
        .with_for_update()
    )

    if confirmation is None:
        raise PermissionError(
            "Explicit confirmation is required."
        )

    # 2. Check for an existing quotation after acquiring the lock.
    # This makes concurrent retries return the original result.
    existing_quote = db.scalar(
        select(Quotation).where(
            Quotation.idempotency_key == idempotency_key
        )
    )

    if existing_quote is not None:
        if existing_quote.created_by != user.id:
            raise PermissionError(
                "This request belongs to another user."
            )

        # A key cannot be reused with different quotation details.
        same_request = (
            existing_quote.customer_id == customer_id
            and existing_quote.service_id == service_id
            and existing_quote.quantity == quantity
            and existing_quote.discount_pct == requested_discount_pct
            and confirmation.request_hash == request_hash
        )

        if not same_request:
            raise ValueError(
                "This idempotency key has already been used "
                "for different quotation details."
            )

        return {
            "status": "already_created",
            "quotation_id": str(existing_quote.id),
            "total_rial": existing_quote.total_rial,
            "quotation_status": existing_quote.status,
            "created": False,
        }

    # 3. Reject an already-consumed confirmation.
    if confirmation.consumed_at is not None:
        raise ValueError(
            "Confirmation has already been consumed."
        )

    # 4. Recalculate using current database values.
    preview = calculate_quote(
        db=db,
        user=user,
        customer_id=customer_id,
        service_id=service_id,
        quantity=quantity,
        requested_discount_pct=requested_discount_pct,
    )

    current_hash = create_request_hash(preview)

    if current_hash != request_hash:
        raise ValueError(
            "Quotation details have changed. "
            "Please create a new preview and confirm again."
        )

    if confirmation.request_hash != current_hash:
        raise ValueError(
            "Confirmation does not match quotation details."
        )

    # 5. Create the quotation.
    quotation = Quotation(
        customer_id=customer_id,
        service_id=service_id,
        created_by=user.id,
        branch=preview["branch"],
        quantity=quantity,
        unit_price_rial=preview["unit_price_rial"],
        discount_pct=requested_discount_pct,
        subtotal_rial=preview["subtotal_rial"],
        discount_rial=preview["discount_rial"],
        total_rial=preview["total_rial"],
        status="open",
        idempotency_key=idempotency_key,
    )

    db.add(quotation)
    db.flush()

    # 6. Consume the confirmation in the same transaction.
    confirmation.consumed_at = datetime.now(timezone.utc)

    # 7. Record auditable events.
    db.add_all([
        QuotationEvent(
            quotation_id=quotation.id,
            user_id=user.id,
            event_type="confirmed",
            details={
                "operation": "create",
                "request_hash": current_hash,
            },
        ),
        QuotationEvent(
            quotation_id=quotation.id,
            user_id=user.id,
            event_type="created",
            details={
                "customer_id": customer_id,
                "service_id": service_id,
                "quantity": quantity,
                "total_rial": preview["total_rial"],
            },
        ),
    ])

    db.flush()

    return {
        "status": "created",
        "quotation_id": str(quotation.id),
        "customer_name": preview["customer_name"],
        "service_name": preview["service_name"],
        "quantity": quantity,
        "total_rial": quotation.total_rial,
        "quotation_status": quotation.status,
        "created": True,
    }
