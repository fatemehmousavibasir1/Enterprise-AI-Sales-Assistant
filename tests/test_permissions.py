
import pytest
from fastapi import HTTPException

from app.core.permissions import (
    enforce_same_branch,
    get_accessible_branches,
)


class FakeUser:
    def __init__(self, role, branch):
        self.role = role
        self.branch = branch


def test_admin_can_access_all_branches():
    admin = FakeUser("admin", "ALL")

    assert get_accessible_branches(admin) is None

    enforce_same_branch(admin, "Tehran")
    enforce_same_branch(admin, "Isfahan")


def test_sales_can_access_own_branch():
    sales = FakeUser("sales", "Tehran")

    assert get_accessible_branches(sales) == ["Tehran"]

    enforce_same_branch(sales, "Tehran")


def test_sales_cannot_access_other_branch():
    sales = FakeUser("sales", "Tehran")

    with pytest.raises(HTTPException) as exc:
        enforce_same_branch(sales, "Isfahan")

    assert exc.value.status_code == 403


def test_analyst_can_access_own_branch():
    analyst = FakeUser("analyst", "Tehran")

    assert get_accessible_branches(analyst) == ["Tehran"]

    enforce_same_branch(analyst, "Tehran")


def test_analyst_cannot_access_other_branch():
    analyst = FakeUser("analyst", "Tehran")

    with pytest.raises(HTTPException) as exc:
        enforce_same_branch(analyst, "Isfahan")

    assert exc.value.status_code == 403
