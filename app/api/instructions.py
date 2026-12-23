
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.permissions import require_admin
from app.database.connection import get_db
from app.database.models import User
from app.instructions.service import (
    InstructionService,
    InstructionServiceError,
)


router = APIRouter(
    prefix="/admin/instructions",
    tags=["Admin Instructions"],
    dependencies=[Depends(require_admin)],
)


class InstructionCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    instruction: str = Field(min_length=1, max_length=3000)
    priority: int = Field(default=100, ge=0, le=10000)


class InstructionUpdateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    instruction: str = Field(min_length=1, max_length=3000)
    priority: int = Field(default=100, ge=0, le=10000)
    is_active: bool = True


def serialize_instruction(item):
    return {
        "id": item.id,
        "title": item.title,
        "instruction": item.instruction,
        "priority": item.priority,
        "is_active": item.is_active,
        "created_by": item.created_by,
        "updated_by": item.updated_by,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


@router.get("")
def list_instructions(
    active_only: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    items = InstructionService.list_instructions(
        db=db,
        active_only=active_only,
    )

    return {
        "items": [serialize_instruction(item) for item in items],
        "count": len(items),
    }


@router.post("", status_code=201)
def create_instruction(
    request: InstructionCreateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    try:
        item = InstructionService.create_instruction(
            db=db,
            title=request.title,
            instruction=request.instruction,
            priority=request.priority,
            user_id=user.id,
        )

        return serialize_instruction(item)

    except InstructionServiceError as exc:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/{instruction_id}")
def update_instruction(
    instruction_id: int,
    request: InstructionUpdateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    try:
        item = InstructionService.update_instruction(
            db=db,
            instruction_id=instruction_id,
            title=request.title,
            instruction=request.instruction,
            priority=request.priority,
            is_active=request.is_active,
            user_id=user.id,
        )

        return serialize_instruction(item)

    except InstructionServiceError as exc:
        db.rollback()
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/{instruction_id}/deactivate")
def deactivate_instruction(
    instruction_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_admin),
):
    try:
        item = InstructionService.deactivate_instruction(
            db=db,
            instruction_id=instruction_id,
            user_id=user.id,
        )

        return {
            "message": "Instruction deactivated successfully.",
            "item": serialize_instruction(item),
        }

    except InstructionServiceError as exc:
        db.rollback()
        raise HTTPException(status_code=404, detail=str(exc))
