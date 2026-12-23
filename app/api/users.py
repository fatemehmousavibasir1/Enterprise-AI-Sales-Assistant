
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import User
from app.api.auth import get_current_user

router = APIRouter(
    tags=["Users and Branches"],
    dependencies=[Depends(get_current_user)],
)


def serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role,
        "branch": user.branch,
        "is_active": user.is_active,
        "created_at": (
            user.created_at.isoformat()
            if user.created_at else None
        ),
    }


@router.get("/users")
def get_users(db: Session = Depends(get_db)):
    users = db.scalars(
        select(User).order_by(User.full_name, User.id)
    ).all()

    return {
        "total": len(users),
        "items": [serialize_user(user) for user in users],
    }


@router.get("/users/{user_id}")
def get_user_detail(
    user_id: int,
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=404,
            detail="User not found",
        )

    return serialize_user(user)


@router.get("/branches")
def get_branches(db: Session = Depends(get_db)):
    rows = db.execute(
        select(
            User.branch,
            func.count(User.id).label("user_count"),
        )
        .group_by(User.branch)
        .order_by(User.branch)
    ).all()

    return {
        "total": len(rows),
        "items": [
            {
                "name": row.branch,
                "user_count": row.user_count,
            }
            for row in rows
        ],
    }


@router.get("/branches/{branch_name}")
def get_branch_detail(
    branch_name: str,
    db: Session = Depends(get_db),
):
    users = db.scalars(
        select(User)
        .where(User.branch == branch_name)
        .order_by(User.full_name, User.id)
    ).all()

    if not users:
        raise HTTPException(
            status_code=404,
            detail="Branch not found",
        )

    return {
        "name": branch_name,
        "user_count": len(users),
        "users": [serialize_user(user) for user in users],
    }
