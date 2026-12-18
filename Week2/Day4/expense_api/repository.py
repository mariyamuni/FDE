from psycopg.errors import UniqueViolation

from database import get_connection


class DuplicateExpenseError(Exception):
    pass


def get_all_expenses():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM expenses ORDER BY id")
            return cursor.fetchall()


def get_expense(expense_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM expenses WHERE id = %s", (expense_id,))
            return cursor.fetchone()


def add_expense(expense):
    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO expenses (id, employee, category, amount, status)
                    VALUES (%s, %s, %s, %s, %s) RETURNING *
                    """,
                    (expense["id"], expense["employee"], expense["category"],
                     expense["amount"], expense["status"]),
                )
                return cursor.fetchone()
    except UniqueViolation as error:
        raise DuplicateExpenseError from error


def delete_expense(expense_id):
    with get_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM expenses WHERE id = %s", (expense_id,))
            return cursor.rowcount > 0
