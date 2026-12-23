
from datetime import date

from app.database.connection import SessionLocal
from app.analytics.service import (
    overdue_customer_balances,
    active_customer_count,
    compare_months,
    customer_purchase_history,
)


def main():
    with SessionLocal() as db:

        # 1. Overdue customer balances
        print("\n=== Overdue Customer Balances ===")

        overdue = overdue_customer_balances(
            db=db,
            report_date=date(2026, 12, 31),
        )

        print(f"Customers with overdue balances: {len(overdue)}")

        for item in overdue[:5]:
            print(
                f"{item['customer_name']}: "
                f"{item['overdue_balance_rial']:,} Rial"
            )

        # 2. Active customers
        print("\n=== Active Customers ===")

        active_count = active_customer_count(
            db=db,
            report_date=date(2026, 12, 31),
        )

        print(f"Active customers: {active_count}")

        # 3. Compare November and December
        print("\n=== Monthly Sales Comparison ===")

        comparison = compare_months(
            db=db,
            first_month=date(2026, 11, 1),
            second_month=date(2026, 12, 1),
        )

        for key, value in comparison.items():
            print(f"{key}: {value}")

        # 4. Customer purchase history
        print("\n=== Customer Purchase History ===")

        history = customer_purchase_history(
            db=db,
            customer_id=1,
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
        )

        print(f"Purchase records: {len(history)}")

        for item in history[:5]:
            print(
                f"{item['purchase_date']} | "
                f"{item['service_name']} | "
                f"{item['net_line_amount_rial']:,} Rial"
            )


if __name__ == "__main__":
    main()
