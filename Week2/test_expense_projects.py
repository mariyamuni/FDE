import asyncio
import importlib
import json
import sys
import tempfile
import unittest
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from psycopg.errors import UniqueViolation


ROOT = Path(__file__).resolve().parent
MODULES = ("main", "models", "service", "repository", "database", "seed_db")


@contextmanager
def project(day):
    directory = ROOT / day / "expense_api"
    sys.path.insert(0, str(directory))
    for name in MODULES:
        sys.modules.pop(name, None)
    try:
        yield importlib.import_module("main"), directory
    finally:
        sys.path.remove(str(directory))
        for name in MODULES:
            sys.modules.pop(name, None)


async def request(app, method, path, body=None):
    data = b"" if body is None else json.dumps(body).encode()
    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
        "method": method, "scheme": "http", "path": path,
        "raw_path": path.encode(), "query_string": b"", "root_path": "",
        "headers": [(b"host", b"test"), (b"content-type", b"application/json")],
        "server": ("test", 80), "client": ("test", 1234),
    }
    messages = []
    received = False

    async def receive():
        nonlocal received
        if not received:
            received = True
            return {"type": "http.request", "body": data, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message):
        messages.append(message)

    await app(scope, receive, send)
    status = next(message["status"] for message in messages if message["type"] == "http.response.start")
    response = b"".join(message.get("body", b"") for message in messages if message["type"] == "http.response.body")
    return status, json.loads(response)


class FakeDatabase:
    def __init__(self, rows):
        self.rows = {row["id"]: {**row, "amount": Decimal(str(row["amount"]))} for row in rows}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def cursor(self):
        return FakeCursor(self.rows)


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.rowcount = 0
        self.result = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, query, parameters=None):
        sql = " ".join(query.split())
        if sql == "SELECT * FROM expenses ORDER BY id":
            self.result = [self.rows[key] for key in sorted(self.rows)]
        elif sql == "SELECT * FROM expenses WHERE id = %s":
            self.result = self.rows.get(parameters[0])
        elif sql.startswith("INSERT INTO expenses"):
            expense_id, employee, category, amount, status = parameters
            if expense_id in self.rows:
                if "ON CONFLICT (id) DO NOTHING" in sql:
                    self.rowcount = 0
                    return
                raise UniqueViolation()
            self.result = {
                "id": expense_id, "employee": employee, "category": category,
                "amount": Decimal(str(amount)), "status": status,
            }
            self.rows[expense_id] = self.result
            self.rowcount = 1
        elif sql == "DELETE FROM expenses WHERE id = %s":
            self.rowcount = int(self.rows.pop(parameters[0], None) is not None)
        else:
            raise AssertionError(f"Unexpected SQL: {sql}")

    def fetchall(self):
        return self.result

    def fetchone(self):
        return self.result


class ExpenseProjectsTest(unittest.TestCase):
    def test_api_and_business_rules(self):
        for day in ("Day3", "Day4"):
            with self.subTest(day=day), project(day) as (module, directory), tempfile.TemporaryDirectory() as temp:
                rows = json.loads((directory / "data" / "expenses.json").read_text(encoding="utf-8"))
                if day == "Day3":
                    data_file = Path(temp) / "expenses.json"
                    data_file.write_text(json.dumps(rows), encoding="utf-8")
                    storage = patch.object(module.repository, "DATA_PATH", data_file)
                else:
                    database = FakeDatabase(rows)
                    storage = patch.object(module.repository, "get_connection", return_value=database)

                with storage:
                    def call(method, path, body=None):
                        return asyncio.run(request(module.app, method, path, body))

                    status, summary = call("GET", "/summary")
                    self.assertEqual(status, 200)
                    self.assertEqual(summary, {
                        "total_claims": 13,
                        "total_amount": 240550.48,
                        "by_approval": {"AUTO_APPROVE": 5, "MANAGER_REVIEW": 5, "FINANCE_REVIEW": 2, "INVALID": 1},
                        "by_category": {"TRAVEL": 71200.0, "MEALS": 2350.5,
                                        "EQUIPMENT": 96999.99, "TRAINING": 69999.99},
                    })
                    status, expenses = call("GET", "/expenses")
                    self.assertEqual(status, 200)
                    self.assertEqual(len(expenses), 13)
                    self.assertEqual([row["id"] for row in expenses], sorted(row["id"] for row in expenses))
                    approvals = {row["id"]: row["approval"] for row in expenses}
                    self.assertEqual(approvals, {
                        1: "AUTO_APPROVE", 2: "AUTO_APPROVE", 3: "MANAGER_REVIEW",
                        4: "MANAGER_REVIEW", 5: "FINANCE_REVIEW", 6: "AUTO_APPROVE",
                        7: "INVALID", 8: "MANAGER_REVIEW", 11: "FINANCE_REVIEW",
                        12: "AUTO_APPROVE", 13: "AUTO_APPROVE", 14: "MANAGER_REVIEW",
                        15: "MANAGER_REVIEW",
                    })
                    self.assertEqual(call("GET", "/expenses/8")[1]["approval"], "MANAGER_REVIEW")
                    self.assertEqual(call("GET", "/expenses/7")[1]["approval"], "INVALID")
                    self.assertEqual(call("GET", "/expenses/999")[0], 404)
                    claim = {"id": 20, "employee": "Test User", "category": "TRAVEL", "amount": 60000}
                    self.assertEqual(call("POST", "/expenses", claim)[1]["approval"], "FINANCE_REVIEW")
                    self.assertEqual(call("POST", "/expenses", claim)[0], 400)
                    self.assertEqual(call("POST", "/expenses", {**claim, "id": 21, "amount": "abc"})[0], 422)
                    self.assertEqual(call("POST", "/expenses", {**claim, "id": 22, "amount": -5})[0], 422)
                    self.assertEqual(call("GET", "/summary")[1]["total_claims"], 14)
                    self.assertEqual(call("DELETE", "/expenses/20"), (200, {"deleted": 20}))
                    self.assertEqual(call("DELETE", "/expenses/20")[0], 404)

                    service = module.service
                    missing_employee = {"employee": None, "category": "TRAVEL", "amount": 60000}
                    self.assertEqual(service.determine_approval(missing_employee), "INVALID")
                    self.assertNotIn("approval", missing_employee)
                    self.assertEqual(service.with_approval(missing_employee)["approval"], "INVALID")
                    self.assertEqual(service.determine_approval({**missing_employee, "employee": "   "}), "INVALID")

    def test_seed_is_idempotent(self):
        with project("Day4") as (_, directory):
            seed = importlib.import_module("seed_db")
            database = FakeDatabase([])
            with patch.object(seed, "get_connection", return_value=database):
                seed.seed_db()
                seed.seed_db()
            self.assertEqual(len(database.rows), 13)
            self.assertIsNone(database.rows[7]["employee"])


if __name__ == "__main__":
    unittest.main()
