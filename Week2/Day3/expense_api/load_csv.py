import csv
import json
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent / "data"


def load_csv():
    expenses = []
    seen_ids = set()
    skipped_ids = []

    with (DATA_DIR / "expenses.csv").open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            try:
                expense_id = int(row["id"])
                amount = float(row["amount"])
            except ValueError:
                skipped_ids.append(row["id"])
                continue
            if amount <= 0 or expense_id in seen_ids:
                skipped_ids.append(row["id"])
                continue
            seen_ids.add(expense_id)
            expenses.append({
                "id": expense_id,
                "employee": row["employee"].strip() or None,
                "category": row["category"],
                "amount": amount,
                "status": "PENDING",
            })

    with (DATA_DIR / "expenses.json").open("w", encoding="utf-8") as file:
        json.dump(expenses, file, indent=2)
    print(f"Loaded {len(expenses)}, skipped {len(skipped_ids)} (ids {', '.join(skipped_ids)})")


if __name__ == "__main__":
    load_csv()
