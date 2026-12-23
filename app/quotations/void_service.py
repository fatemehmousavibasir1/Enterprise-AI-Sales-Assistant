
import hashlib
import json
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import (
    User,
    Quotation,
    QuotationEvent,
    QuotationConfirmation,
)


def make_void_hash(details: dict) -> str:
    payload = json.dumps(
        details,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def get_void_preview(
    db: Session,
    user: User,
    quotation_id: str,
) -> dict:
    quotation = db.scalar(
        select(Quotation).where(
            Quotation.id == quotation_id
        )
    )

    if quotation is None:
        raise ValueError("Quotation not found.")

    if user.role != "admin" and quotation.branch != user.branch:
        raise PermissionError("Access to another branch is forbidden.")

    if quotation.status != "open":
        raise ValueError("Only open quotations can be voided.")

    details = {
        "quotation_id": str(quotation.id),
        "customer_id": quotation.customer_id,
        "service_id": quotation.service_id,
        "created_by": quotation.created_by,
        "branch": quotation.branch,
        "quantity": quotation.quantity,
        "unit_price_rial": quotation.unit_price_rial,
        "discount_pct": quotation.discount_pct,
        "subtotal_rial": quotation.subtotal_rial,
        "discount_rial": quotation.discount_rial,
        "total_rial": quotation.total_rial,
        "status": quotation.status,
    }

    return {
        **details,
        "request_hash": make_void_hash(details),
        "confirmation_required": True,
        "voided": False,
    }


def void_quotation(
    db: Session,
    user: User,
    quotation_id: str,
    request_hash: str,
    idempotency_key: str,
) -> dict:
    # Lock confirmation first to serialize duplicate requests.
    confirmation = db.scalar(
        select(QuotationConfirmation)
        .where(
            QuotationConfirmation.user_id == user.id,
            QuotationConfirmation.operation == "void",
            QuotationConfirmation.idempotency_key == idempotency_key,
        )
        .with_for_update()
    )

    if confirmation is None:
        raise PermissionError("Explicit void confirmation is required.")

    if confirmation.request_hash != request_hash:
        raise ValueError("Confirmation does not match the request.")

    # Lock quotation before changing its status.
    quotation = db.scalar(
        select(Quotation)
        .where(Quotation.id == quotation_id)
        .with_for_update()
    )

    if quotation is None:
        raise ValueError("Quotation not found.")

    if user.role != "admin" and quotation.branch != user.branch:
        raise PermissionError("Access to another branch is forbidden.")

    # Safe retry: do not create another event.
    if quotation.status == "void":
        if confirmation.consumed_at is None:
            confirmation.consumed_at = datetime.now(timezone.utc)

        return {
            "status": "already_voided",
            "quotation_id": str(quotation.id),
            "quotation_status": quotation.status,
            "voided": False,
        }

    if quotation.status != "open":
        raise ValueError("Quotation cannot be voided in its current state.")

    if confirmation.consumed_at is not None:
        raise ValueError("Confirmation has already been consumed.")

    # Rebuild the exact preview and verify it has not changed.
    details = {
        "quotation_id": str(quotation.id),
        "customer_id": quotation.customer_id,
        "service_id": quotation.service_id,
        "created_by": quotation.created_by,
        "branch": quotation.branch,
        "quantity": quotation.quantity,
        "unit_price_rial": quotation.unit_price_rial,
        "discount_pct": quotation.discount_pct,
        "subtotal_rial": quotation.subtotal_rial,
        "discount_rial": quotation.discount_rial,
        "total_rial": quotation.total_rial,
        "status": quotation.status,
    }

    current_hash = make_void_hash(details)

    if current_hash != request_hash:
        raise ValueError(
            "Quotation details have changed. "
            "Please request a new void preview and confirmation."
        )

    quotation.status = "void"
    quotation.voided_at = datetime.now(timezone.utc)
    quotation.voided_by = user.id

    confirmation.consumed_at = datetime.now(timezone.utc)

    db.add(
        QuotationEvent(
            quotation_id=quotation.id,
            user_id=user.id,
            event_type="voided",
            details={
                "request_hash": current_hash,
                "previous_status": "open",
                "new_status": "void",
            },
        )
    )

    db.flush()

    return {
        "status": "voided",
        "quotation_id": str(quotation.id),
        "quotation_status": quotation.status,
        "total_rial": quotation.total_rial,
        "voided": True,
    }
