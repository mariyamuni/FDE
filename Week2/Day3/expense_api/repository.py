import json
from pathlib import Path
from threading import RLock


DATA_PATH = Path(__file__).resolve().parent / "data" / "expenses.json"
lock = RLock()


class DuplicateExpenseError(Exception):
    pass


def read_expenses():
    with DATA_PATH.open(encoding="utf-8") as file:
        return json.load(file)


def write_expenses(expenses):
    with DATA_PATH.open("w", encoding="utf-8") as file:
        json.dump(expenses, file, indent=2)


def get_all_expenses():
    with lock:
        return sorted(read_expenses(), key=lambda expense: expense["id"])


def get_expense(expense_id):
    with lock:
        return next((expense for expense in read_expenses() if expense["id"] == expense_id), None)


def add_expense(expense):
    with lock:
        expenses = read_expenses()
        if any(row["id"] == expense["id"] for row in expenses):
            raise DuplicateExpenseError
        expenses.append(expense)
        write_expenses(expenses)
        return expense


def delete_expense(expense_id):
    with lock:
        expenses = read_expenses()
        remaining = [expense for expense in expenses if expense["id"] != expense_id]
        if len(remaining) == len(expenses):
            return False
        write_expenses(remaining)
        return True
