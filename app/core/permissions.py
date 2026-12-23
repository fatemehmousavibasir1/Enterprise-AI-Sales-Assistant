
from fastapi import Depends, HTTPException, status

from app.api.auth import get_current_user
from app.database.models import User


VALID_ROLES = {"admin", "sales", "analyst"}


def require_roles(*allowed_roles: str):
    invalid_roles = set(allowed_roles) - VALID_ROLES

    if invalid_roles:
        raise ValueError(f"Invalid roles: {invalid_roles}")

    def dependency(
        user: User = Depends(get_current_user),
    ) -> User:
        if user.role not in VALID_ROLES:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid user role",
            )

        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )

        return user

    return dependency


require_admin = require_roles("admin")

require_sales = require_roles("admin", "sales")

require_report_access = require_roles(
    "admin",
    "sales",
    "analyst",
)


def enforce_same_branch(
    user: User,
    resource_branch: str,
) -> None:
    if user.role == "admin":
        return

    if user.branch != resource_branch:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access to another branch is forbidden",
        )


def get_accessible_branches(user: User) -> list[str] | None:
    if user.role == "admin":
        return None

    return [user.branch]
