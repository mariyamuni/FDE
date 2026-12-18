import json
from pathlib import Path

from database import get_connection


def seed_db():
    json_path = Path(__file__).resolve().parent / "data" / "expenses.json"
    with json_path.open(encoding="utf-8") as file:
        expenses = json.load(file)

    inserted = 0
    with get_connection() as connection:
        with connection.cursor() as cursor:
            for expense in expenses:
                cursor.execute(
                    """
                    INSERT INTO expenses (id, employee, category, amount, status)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                    """,
                    (expense["id"], expense["employee"], expense["category"],
                     expense["amount"], expense["status"]),
                )
                inserted += cursor.rowcount
    print(f"Inserted {inserted}, skipped {len(expenses) - inserted} existing ids")


if __name__ == "__main__":
    seed_db()
