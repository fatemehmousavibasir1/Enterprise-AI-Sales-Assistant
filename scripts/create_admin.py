
from getpass import getpass

from sqlalchemy import select

from app.database.connection import SessionLocal
from app.database.models import User
from app.core.security import hash_password


def main():
    with SessionLocal() as db:
        existing = db.scalar(
            select(User).where(User.username == "admin")
        )

        if existing:
            print("Admin account already exists.")
            return

        password = getpass("Admin password: ")
        confirmation = getpass("Confirm admin password: ")

        if len(password) < 12:
            print("Password must contain at least 12 characters.")
            return

        if password != confirmation:
            print("Passwords do not match.")
            return

        admin = User(
            username="admin",
            full_name="System Administrator",
            role="admin",
            branch="ALL",
            password_hash=hash_password(password),
            is_active=True,
        )

        db.add(admin)
        db.commit()

        print("Admin account created successfully.")


if __name__ == "__main__":
    main()
