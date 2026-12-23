
from uuid import UUID, uuid4
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import User
from app.core.permissions import require_sales

from app.quotations.service import (
    calculate_quote,
    create_request_hash,
    create_quotation,
)

from app.quotations.confirmation import register_confirmation

from app.quotations.void_service import (
    get_void_preview,
    void_quotation,
)


router = APIRouter(
    prefix="/quotations",
    tags=["Quotations"],
)


class QuotationPreviewRequest(BaseModel):
    customer_id: int = Field(gt=0)
    service_id: int = Field(gt=0)
    quantity: int = Field(gt=0)
    requested_discount_pct: int = Field(
        default=0,
        ge=0,
        le=100,
    )


class QuotationConfirmationRequest(BaseModel):
    request_hash: str = Field(min_length=64, max_length=64)
    idempotency_key: str = Field(min_length=1, max_length=100)
    operation: Literal["create", "void"] = "create"


class QuotationCreateRequest(QuotationPreviewRequest):
    request_hash: str = Field(min_length=64, max_length=64)
    idempotency_key: str = Field(min_length=1, max_length=100)


class QuotationVoidPreviewRequest(BaseModel):
    quotation_id: UUID


class QuotationVoidRequest(BaseModel):
    quotation_id: UUID
    request_hash: str = Field(min_length=64, max_length=64)
    idempotency_key: str = Field(min_length=1, max_length=100)


@router.post("/preview")
def quotation_preview(
    request: QuotationPreviewRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_sales),
):
    try:
        preview = calculate_quote(
            db=db,
            user=user,
            customer_id=request.customer_id,
            service_id=request.service_id,
            quantity=request.quantity,
            requested_discount_pct=request.requested_discount_pct,
        )

        return {
            "status": "preview",
            "message": "Review all quotation details before confirmation.",
            "quotation": preview,
            "request_hash": create_request_hash(preview),
            "idempotency_key": str(uuid4()),
            "confirmation_required": True,
            "created": False,
        }

    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/confirm")
def confirm_quotation(
    request: QuotationConfirmationRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_sales),
):
    try:
        result = register_confirmation(
            db=db,
            user_id=user.id,
            operation=request.operation,
            request_hash=request.request_hash,
            idempotency_key=request.idempotency_key,
        )

        db.commit()

        return {
            **result,
            "operation": request.operation,
            "message": "Confirmation recorded. The operation has not been executed yet.",
            "created": False,
            "voided": False,
        }

    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))

    except Exception:
        db.rollback()
        raise


@router.post("/create")
def create_quotation_endpoint(
    request: QuotationCreateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_sales),
):
    try:
        result = create_quotation(
            db=db,
            user=user,
            customer_id=request.customer_id,
            service_id=request.service_id,
            quantity=request.quantity,
            requested_discount_pct=request.requested_discount_pct,
            request_hash=request.request_hash,
            idempotency_key=request.idempotency_key,
        )

        db.commit()
        return result

    except PermissionError as exc:
        db.rollback()
        raise HTTPException(status_code=403, detail=str(exc))

    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))

    except Exception:
        db.rollback()
        raise


@router.post("/void/preview")
def quotation_void_preview(
    request: QuotationVoidPreviewRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_sales),
):
    try:
        preview = get_void_preview(
            db=db,
            user=user,
            quotation_id=str(request.quotation_id),
        )

        return {
            "status": "void_preview",
            "message": "Review the quotation before confirming cancellation.",
            "quotation": preview,
            "request_hash": preview["request_hash"],
            "idempotency_key": str(uuid4()),
            "confirmation_required": True,
            "voided": False,
        }

    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/void")
def quotation_void_endpoint(
    request: QuotationVoidRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_sales),
):
    try:
        result = void_quotation(
            db=db,
            user=user,
            quotation_id=str(request.quotation_id),
            request_hash=request.request_hash,
            idempotency_key=request.idempotency_key,
        )

        db.commit()
        return result

    except PermissionError as exc:
        db.rollback()
        raise HTTPException(status_code=403, detail=str(exc))

    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))

    except Exception:
        db.rollback()
        raise
