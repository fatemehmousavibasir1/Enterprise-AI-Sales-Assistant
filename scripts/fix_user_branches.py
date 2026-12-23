
from sqlalchemy import text
from app.database.connection import engine


updates = {
    "sales_tehran": "تهران",
    "analyst_tehran": "تهران",
    "sales_isfahan": "اصفهان",
}

with engine.begin() as connection:
    for username, branch in updates.items():
        connection.execute(
            text("""
                UPDATE app.users
                SET branch = :branch
                WHERE username = :username
            """),
            {
                "username": username,
                "branch": branch,
            },
        )

print("User branches updated successfully.")
