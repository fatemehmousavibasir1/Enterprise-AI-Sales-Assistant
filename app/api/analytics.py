
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import User
from app.core.permissions import require_report_access
from app.analytics.service import (
    net_sales,
    top_services,
    overdue_customer_balances,
    active_customer_count,
    compare_months,
    customer_purchase_history,
)


router = APIRouter(
    prefix="/analytics",
    tags=["Analytics"],
)


def get_user_branch(user: User) -> str | None:
    """
    Admin can access all branches.
    Other users are restricted to their own branch.
    """
    if user.role == "admin":
        return None

    return user.branch


@router.get("/net-sales")
def get_net_sales(
    start_date: date,
    end_date: date,
    service_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
    user: User = Depends(require_report_access),
):
    try:
        total = net_sales(
            db=db,
            start_date=start_date,
            end_date=end_date,
            branch=get_user_branch(user),
            service_id=service_id,
        )
        return {
            "start_date": start_date,
            "end_date": end_date,
            "service_id": service_id,
            "net_sales_rial": total,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/top-services")
def get_top_services(
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db),
    user: User = Depends(require_report_access),
):
    try:
        return {
            "items": top_services(
                db=db,
                start_date=start_date,
                end_date=end_date,
                branch=get_user_branch(user),
            )
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/overdue-balances")
def get_overdue_balances(
    report_date: date,
    db: Session = Depends(get_db),
    user: User = Depends(require_report_access),
):
    return {
        "report_date": report_date,
        "items": overdue_customer_balances(
            db=db,
            report_date=report_date,
            branch=get_user_branch(user),
        ),
    }


@router.get("/active-customers")
def get_active_customers(
    report_date: date,
    db: Session = Depends(get_db),
    user: User = Depends(require_report_access),
):
    return {
        "report_date": report_date,
        "active_customer_count": active_customer_count(
            db=db,
            report_date=report_date,
            branch=get_user_branch(user),
        ),
    }


@router.get("/compare-months")
def get_monthly_comparison(
    first_month: date,
    second_month: date,
    db: Session = Depends(get_db),
    user: User = Depends(require_report_access),
):
    try:
        return compare_months(
            db=db,
            first_month=first_month,
            second_month=second_month,
            branch=get_user_branch(user),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/customer-history/{customer_id}")
def get_customer_history(
    customer_id: int,
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db),
    user: User = Depends(require_report_access),
):
    try:
        return {
            "customer_id": customer_id,
            "items": customer_purchase_history(
                db=db,
                customer_id=customer_id,
                start_date=start_date,
                end_date=end_date,
                branch=get_user_branch(user),
            ),
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
