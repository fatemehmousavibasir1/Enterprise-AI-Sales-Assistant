
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import QuotationConfirmation


def register_confirmation(
    db: Session,
    user_id: int,
    operation: str,
    request_hash: str,
    idempotency_key: str,
) -> dict:
    """
    Register explicit user confirmation.
    The confirmation is tied to one user and exact request details.
    """

    if operation not in {"create", "void"}:
        raise ValueError("Unsupported confirmation operation.")

    existing = db.scalar(
        select(QuotationConfirmation).where(
            QuotationConfirmation.user_id == user_id,
            QuotationConfirmation.operation == operation,
            QuotationConfirmation.idempotency_key == idempotency_key,
        )
    )

    if existing:
        if existing.request_hash != request_hash:
            raise ValueError(
                "Confirmation key cannot be reused with changed details."
            )

        return {
            "confirmation_id": str(existing.id),
            "status": "already_confirmed",
        }

    confirmation = QuotationConfirmation(
        id=uuid.uuid4(),
        user_id=user_id,
        operation=operation,
        request_hash=request_hash,
        idempotency_key=idempotency_key,
    )

    db.add(confirmation)
    db.flush()

    return {
        "confirmation_id": str(confirmation.id),
        "status": "confirmed",
    }
