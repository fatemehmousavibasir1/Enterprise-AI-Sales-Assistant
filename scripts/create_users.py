from getpass import getpass

from sqlalchemy import select

from app.database.connection import SessionLocal
from app.database.models import User
from app.core.security import hash_password


USERS = [
    {
        "username": "sales_tehran",
        "full_name": "Tehran Sales Representative",
        "role": "sales",
        "branch": "Tehran",
    },
    {
        "username": "analyst_tehran",
        "full_name": "Tehran Analyst",
        "role": "analyst",
        "branch": "Tehran",
    },
    {
        "username": "sales_isfahan",
        "full_name": "Isfahan Sales Representative",
        "role": "sales",
        "branch": "Isfahan",
    },
]


def main():
    with SessionLocal() as db:
        for item in USERS:
            existing = db.scalar(
                select(User).where(User.username == item["username"])
            )

            if existing:
                print(f'{item["username"]}: already exists')
                continue

            print(f'\nCreate password for {item["username"]}')
            password = getpass("Password: ")
            confirmation = getpass("Confirm password: ")

            if len(password) < 12:
                print("Password must contain at least 12 characters.")
                continue

            if password != confirmation:
                print("Passwords do not match.")
                continue

            user = User(
                **item,
                password_hash=hash_password(password),
            )

            db.add(user)
            db.commit()
            print(f'{item["username"]}: created successfully')


if __name__ == "__main__":
    main()