
import uuid

import pytest
from sqlalchemy import select, func

from app.database.connection import SessionLocal
from app.database.models import (
    Quotation,
    QuotationEvent,
    User,
)
from app.quotations.service import create_quotation
from app.quotations.confirmation import register_confirmation


def test_failed_quotation_creation_rolls_back():
    db = SessionLocal()

    try:
        user = db.scalar(
            select(User).where(User.username == "sales_isfahan")
        )
        assert user is not None

        idempotency_key = f"rollback-test-{uuid.uuid4()}"

        quotation_count_before = db.scalar(
            select(func.count()).select_from(Quotation)
        )

        event_count_before = db.scalar(
            select(func.count()).select_from(QuotationEvent)
        )

        # Register an explicit confirmation with an invalid hash.
        register_confirmation(
            db=db,
            user_id=user.id,
            operation="create",
            request_hash="invalid-request-hash",
            idempotency_key=idempotency_key,
        )

        db.flush()

        # Creation must fail because the hash does not match
        # the actual quotation preview.
        with pytest.raises(ValueError):
            create_quotation(
                db=db,
                user=user,
                customer_id=2,
                service_id=1,
                quantity=2,
                requested_discount_pct=0,
                request_hash="invalid-request-hash",
                idempotency_key=idempotency_key,
            )

        # Roll back the confirmation and every pending change.
        db.rollback()

        quotation_count_after = db.scalar(
            select(func.count()).select_from(Quotation)
        )

        event_count_after = db.scalar(
            select(func.count()).select_from(QuotationEvent)
        )

        assert quotation_count_after == quotation_count_before
        assert event_count_after == event_count_before

        confirmation_count = db.scalar(
            select(func.count()).select_from(
                __import__(
                    "app.database.models",
                    fromlist=["QuotationConfirmation"],
                ).QuotationConfirmation
            ).where(
                __import__(
                    "app.database.models",
                    fromlist=["QuotationConfirmation"],
                ).QuotationConfirmation.idempotency_key == idempotency_key
            )
        )

        assert confirmation_count == 0

    finally:
        db.rollback()
        db.close()
