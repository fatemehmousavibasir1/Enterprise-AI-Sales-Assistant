
from datetime import date
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.orm import Session


# Shared SQL expression: calculate net line amount accurately.
NET_AMOUNT = """
    lines.qty::numeric
    * lines.unit_rial::numeric
    * (100 - lines.discount_pct)::numeric
    / 100.0
"""


def _branch_filter(branch: str | None) -> str:
    if branch is None:
        return ""

    return " AND customers.branch = :branch"


def _params(
    start_date: date,
    end_date: date,
    branch: str | None,
) -> dict:
    result = {
        "start_date": start_date,
        "end_date": end_date,
    }

    if branch is not None:
        result["branch"] = branch

    return result


# 1. Net sales in a date range
def net_sales(
    db: Session,
    start_date: date,
    end_date: date,
    branch: str | None = None,
    service_id: int | None = None,
) -> int:
    if start_date > end_date:
        raise ValueError("start_date must be before end_date")

    query = f"""
        SELECT COALESCE(SUM({NET_AMOUNT}), 0)
        FROM source.invoices AS invoices
        JOIN source.lines AS lines
            ON lines.invoice_id = invoices.id
        JOIN source.customers AS customers
            ON customers.id = invoices.customer_id
        WHERE invoices.status = 'posted'
          AND invoices.issued BETWEEN :start_date AND :end_date
          {_branch_filter(branch)}
    """

    params = _params(start_date, end_date, branch)

    if service_id is not None:
        query += " AND lines.service_id = :service_id"
        params["service_id"] = service_id

    result = db.execute(text(query), params).scalar_one()

    return int(Decimal(result or 0))


# 2. Top 3 services by net sales
def top_services(
    db: Session,
    start_date: date,
    end_date: date,
    branch: str | None = None,
) -> list[dict]:
    if start_date > end_date:
        raise ValueError("start_date must be before end_date")

    query = f"""
        SELECT
            services.id AS service_id,
            services.name AS service_name,
            SUM({NET_AMOUNT}) AS net_sales
        FROM source.invoices AS invoices
        JOIN source.lines AS lines
            ON lines.invoice_id = invoices.id
        JOIN source.services AS services
            ON services.id = lines.service_id
        JOIN source.customers AS customers
            ON customers.id = invoices.customer_id
        WHERE invoices.status = 'posted'
          AND invoices.issued BETWEEN :start_date AND :end_date
          {_branch_filter(branch)}
        GROUP BY services.id, services.name
        ORDER BY net_sales DESC, services.id
        LIMIT 3
    """

    rows = db.execute(
        text(query),
        _params(start_date, end_date, branch),
    ).mappings().all()

    return [
        {
            "service_id": row["service_id"],
            "service_name": row["service_name"],
            "net_sales_rial": int(Decimal(row["net_sales"] or 0)),
        }
        for row in rows
    ]


# 3. Overdue customer balances as of a given date
def overdue_customer_balances(
    db: Session,
    report_date: date,
    branch: str | None = None,
) -> list[dict]:
    query = f"""
        WITH invoice_totals AS (
            SELECT
                invoices.id AS invoice_id,
                invoices.customer_id,
                invoices.due,
                SUM({NET_AMOUNT}) AS invoice_amount
            FROM source.invoices AS invoices
            JOIN source.lines AS lines
                ON lines.invoice_id = invoices.id
            JOIN source.customers AS customers
                ON customers.id = invoices.customer_id
            WHERE invoices.status = 'posted'
              AND invoices.due < :report_date
              {_branch_filter(branch)}
            GROUP BY invoices.id, invoices.customer_id, invoices.due
        ),
        balances AS (
            SELECT
                invoice_totals.customer_id,
                invoice_totals.invoice_id,
                GREATEST(
                    invoice_totals.invoice_amount
                    - COALESCE((
                        SELECT SUM(payments.amount_rial)
                        FROM source.payments AS payments
                        WHERE payments.invoice_id =
                            invoice_totals.invoice_id
                          AND payments.paid_on <= :report_date
                    ), 0),
                    0
                ) AS remaining_balance
            FROM invoice_totals
        )
        SELECT
            customers.id AS customer_id,
            customers.name AS customer_name,
            SUM(balances.remaining_balance) AS overdue_balance
        FROM balances
        JOIN source.customers AS customers
            ON customers.id = balances.customer_id
        GROUP BY customers.id, customers.name
        HAVING SUM(balances.remaining_balance) > 0
        ORDER BY overdue_balance DESC
    """

    rows = db.execute(
        text(query),
        {
            "report_date": report_date,
            **({"branch": branch} if branch is not None else {}),
        },
    ).mappings().all()

    return [
        {
            "customer_id": row["customer_id"],
            "customer_name": row["customer_name"],
            "overdue_balance_rial": int(
                Decimal(row["overdue_balance"])
            ),
        }
        for row in rows
    ]


# 4. Active customer count in the 90-day window
def active_customer_count(
    db: Session,
    report_date: date,
    branch: str | None = None,
) -> int:
    query = f"""
        SELECT COUNT(DISTINCT invoices.customer_id)
        FROM source.invoices AS invoices
        JOIN source.customers AS customers
            ON customers.id = invoices.customer_id
        WHERE invoices.status = 'posted'
          AND invoices.issued >= :window_start
          AND invoices.issued <= :report_date
          {_branch_filter(branch)}
    """

    params = {
        "window_start": date.fromordinal(report_date.toordinal() - 89),
        "report_date": report_date,
    }

    if branch is not None:
        params["branch"] = branch

    result = db.execute(text(query), params).scalar_one()

    return int(result)


# 5. Compare sales between two calendar months
def compare_months(
    db: Session,
    first_month: date,
    second_month: date,
    branch: str | None = None,
) -> dict:
    if first_month.day != 1 or second_month.day != 1:
        raise ValueError("Month dates must be the first day of each month")

    query = f"""
        SELECT
            COALESCE(SUM(
                CASE
                    WHEN invoices.issued >= :first_start
                     AND invoices.issued < :first_end
                    THEN {NET_AMOUNT}
                    ELSE 0
                END
            ), 0) AS first_sales,

            COALESCE(SUM(
                CASE
                    WHEN invoices.issued >= :second_start
                     AND invoices.issued < :second_end
                    THEN {NET_AMOUNT}
                    ELSE 0
                END
            ), 0) AS second_sales

        FROM source.invoices AS invoices
        JOIN source.lines AS lines
            ON lines.invoice_id = invoices.id
        JOIN source.customers AS customers
            ON customers.id = invoices.customer_id
        WHERE invoices.status = 'posted'
          AND (
              (
                  invoices.issued >= :first_start
                  AND invoices.issued < :first_end
              )
              OR
              (
                  invoices.issued >= :second_start
                  AND invoices.issued < :second_end
              )
          )
          {_branch_filter(branch)}
    """

    def next_month(month: date) -> date:
        if month.month == 12:
            return date(month.year + 1, 1, 1)
        return date(month.year, month.month + 1, 1)

    params = {
        "first_start": first_month,
        "first_end": next_month(first_month),
        "second_start": second_month,
        "second_end": next_month(second_month),
    }

    if branch is not None:
        params["branch"] = branch

    row = db.execute(text(query), params).mappings().one()

    first_sales = int(Decimal(row["first_sales"] or 0))
    second_sales = int(Decimal(row["second_sales"] or 0))

    difference = second_sales - first_sales

    percentage_change = (
        round((difference / first_sales) * 100, 2)
        if first_sales != 0
        else None
    )

    return {
        "first_month": first_month.isoformat(),
        "first_sales_rial": first_sales,
        "second_month": second_month.isoformat(),
        "second_sales_rial": second_sales,
        "difference_rial": difference,
        "percentage_change": percentage_change,
        "explanation": (
            "Percentage change is undefined because the first month "
            "has zero sales."
            if first_sales == 0
            else None
        ),
    }


# 6. Customer purchase history
def customer_purchase_history(
    db: Session,
    customer_id: int,
    start_date: date,
    end_date: date,
    branch: str | None = None,
) -> list[dict]:
    if start_date > end_date:
        raise ValueError("start_date must be before end_date")

    query = f"""
        SELECT
            invoices.id AS invoice_id,
            invoices.issued AS purchase_date,
            services.id AS service_id,
            services.name AS service_name,
            SUM({NET_AMOUNT}) AS net_line_amount
        FROM source.invoices AS invoices
        JOIN source.lines AS lines
            ON lines.invoice_id = invoices.id
        JOIN source.services AS services
            ON services.id = lines.service_id
        JOIN source.customers AS customers
            ON customers.id = invoices.customer_id
        WHERE invoices.status = 'posted'
          AND invoices.customer_id = :customer_id
          AND invoices.issued BETWEEN :start_date AND :end_date
          {_branch_filter(branch)}
        GROUP BY
            invoices.id,
            invoices.issued,
            services.id,
            services.name
        ORDER BY invoices.issued DESC, invoices.id DESC
    """

    params = {
        "customer_id": customer_id,
        "start_date": start_date,
        "end_date": end_date,
    }

    if branch is not None:
        params["branch"] = branch

    rows = db.execute(text(query), params).mappings().all()

    return [
        {
            "invoice_id": row["invoice_id"],
            "purchase_date": row["purchase_date"].isoformat(),
            "service_id": row["service_id"],
            "service_name": row["service_name"],
            "net_line_amount_rial": int(
                Decimal(row["net_line_amount"] or 0)
            ),
        }
        for row in rows
    ]
