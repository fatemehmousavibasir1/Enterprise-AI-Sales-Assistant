
import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from sqlalchemy import select, func, delete

from app.database.connection import SessionLocal
from app.database.models import (
    User,
    Quotation,
    QuotationEvent,
    QuotationConfirmation,
)
from app.quotations.service import (
    calculate_quote,
    create_request_hash,
    create_quotation,
)
from app.quotations.confirmation import register_confirmation


def test_concurrent_creation_creates_only_one_quotation():
    idempotency_key = f"concurrency-{uuid.uuid4()}"
    barrier = Barrier(2)

    setup_db = SessionLocal()

    try:
        user = setup_db.scalar(
            select(User).where(User.username == "sales_isfahan")
        )
        assert user is not None

        user_id = user.id

        preview = calculate_quote(
            db=setup_db,
            user=user,
            customer_id=2,
            service_id=1,
            quantity=2,
            requested_discount_pct=0,
        )

        request_hash = create_request_hash(preview)

        register_confirmation(
            db=setup_db,
            user_id=user_id,
            operation="create",
            request_hash=request_hash,
            idempotency_key=idempotency_key,
        )

        setup_db.commit()

    finally:
        setup_db.close()

    def create_worker():
        db = SessionLocal()

        try:
            user = db.get(User, user_id)
            assert user is not None

            # Both workers start the operation together.
            barrier.wait(timeout=10)

            result = create_quotation(
                db=db,
                user=user,
                customer_id=2,
                service_id=1,
                quantity=2,
                requested_discount_pct=0,
                request_hash=request_hash,
                idempotency_key=idempotency_key,
            )

            db.commit()
            return result

        except Exception:
            db.rollback()
            raise

        finally:
            db.close()

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(create_worker),
                executor.submit(create_worker),
            ]

            results = [future.result(timeout=30) for future in futures]

        statuses = sorted(result["status"] for result in results)

        assert statuses == ["already_created", "created"]

        quotation_ids = {
            result["quotation_id"] for result in results
        }

        assert len(quotation_ids) == 1

        verification_db = SessionLocal()

        try:
            quotation_count = verification_db.scalar(
                select(func.count())
                .select_from(Quotation)
                .where(
                    Quotation.idempotency_key == idempotency_key
                )
            )

            assert quotation_count == 1

            quotation = verification_db.scalar(
                select(Quotation).where(
                    Quotation.idempotency_key == idempotency_key
                )
            )

            event_count = verification_db.scalar(
                select(func.count())
                .select_from(QuotationEvent)
                .where(
                    QuotationEvent.quotation_id == quotation.id
                )
            )

            assert event_count == 2

        finally:
            verification_db.close()

    finally:
        # Remove test data after verification.
        cleanup_db = SessionLocal()

        try:
            confirmation = cleanup_db.scalar(
                select(QuotationConfirmation).where(
                    QuotationConfirmation.user_id == user_id,
                    QuotationConfirmation.operation == "create",
                    QuotationConfirmation.idempotency_key
                    == idempotency_key,
                )
            )

            quotation = cleanup_db.scalar(
                select(Quotation).where(
                    Quotation.idempotency_key == idempotency_key
                )
            )

            if quotation:
                cleanup_db.execute(
                    delete(QuotationEvent).where(
                        QuotationEvent.quotation_id == quotation.id
                    )
                )
                cleanup_db.delete(quotation)

            if confirmation:
                cleanup_db.delete(confirmation)

            cleanup_db.commit()

        finally:
            cleanup_db.close()
