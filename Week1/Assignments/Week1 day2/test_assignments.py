import csv
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parent


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name)
        self.server = None
        self.addCleanup(self.cleanup)

    def cleanup(self):
        if self.server is not None:
            self.server.terminate()
            self.server.wait(timeout=10)
        self.temp.cleanup()

    def start(self, activity, copy_csv=True):
        shutil.copy(ROOT / activity / "main.py", self.folder / "main.py")
        filename = "enrollments.csv" if activity == "activity_1" else "inventory.csv"
        self.csv_path = self.folder / filename
        if copy_csv:
            shutil.copy(ROOT / activity / filename, self.csv_path)
        self.restart()

    def restart(self):
        if self.server is not None:
            self.server.terminate()
            self.server.wait(timeout=10)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        self.url = f"http://127.0.0.1:{port}"
        env = os.environ.copy()
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        self.server = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "main:app", "--port", str(port)],
            cwd=self.folder, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        for _ in range(100):
            if self.server.poll() is not None:
                self.fail("API server exited before starting")
            try:
                requests.get(self.url + "/openapi.json", timeout=1).raise_for_status()
                return
            except requests.ConnectionError:
                time.sleep(0.1)
        self.fail("API server did not start")

    def request(self, method, path, status, **kwargs):
        response = requests.request(method, self.url + path, timeout=5, **kwargs)
        self.assertEqual(response.status_code, status, response.text)
        return response

    def rows(self):
        with self.csv_path.open(newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            return reader.fieldnames, list(reader)

    def test_enrollment_rules_and_persistence(self):
        self.start("activity_1")
        self.assertEqual(len(self.request("GET", "/enrollments", 200).json()), 3)
        payload = {"student_name": "Divya", "email": "divya@example.com", "course": "FastAPI", "fee_paid": 5000}
        created = self.request("POST", "/enrollments", 201, json=payload).json()
        enrollment_id = created["enrollment_id"]
        path = "/enrollments/" + enrollment_id
        self.assertEqual(created["status"], "Active")
        filtered = self.request("GET", "/enrollments?course=FastAPI&status=Active&search=IV", 200).json()
        self.assertEqual([row["enrollment_id"] for row in filtered], [enrollment_id])
        self.request("POST", "/enrollments", 409, json={**payload, "email": "DIVYA@example.com"})
        self.request("POST", "/enrollments", 422, json={**payload, "email": "bad"})
        self.request("POST", "/enrollments", 422, json={**payload, "email": "other@example.com", "fee_paid": 10001})
        self.request("PATCH", path, 422, json={"status": "Completed"})
        self.request("PATCH", path, 422, json={"course": "FastAPI", "fee_paid": 10001})
        before_invalid = self.csv_path.read_bytes()
        self.request("PATCH", "/enrollments/102", 422, json={"course": "FastAPI"})
        self.request("PATCH", path, 409, json={"email": "ARUN@example.com"})
        self.assertEqual(self.csv_path.read_bytes(), before_invalid)
        before = self.request("GET", path, 200).json()
        updated = self.request("PATCH", path, 200, json={"fee_paid": 7000}).json()
        self.assertEqual(updated, {**before, "fee_paid": 7000})
        replacement = {"student_name": "Divya R", "email": "divya@example.com", "course": "FastAPI", "fee_paid": 10000, "status": "Completed"}
        self.assertEqual(self.request("PUT", path, 200, json=replacement).json(), {"enrollment_id": enrollment_id, **replacement})
        self.request("PUT", path, 422, json={"student_name": "Incomplete"})
        self.restart()
        self.assertEqual(self.request("GET", path, 200).json()["status"], "Completed")
        self.request("PATCH", path, 200, json={"status": "Cancelled"})
        self.request("PATCH", path, 409, json={"status": "Active"})
        self.request("DELETE", path, 204)
        self.request("GET", path, 404)
        self.restart()
        self.request("GET", path, 404)
        new_id = self.request("POST", "/enrollments", 201, json=payload).json()["enrollment_id"]
        self.assertNotEqual(new_id, enrollment_id)
        self.request("GET", "/enrollments/missing", 404)

    def test_inventory_rules_and_persistence(self):
        self.start("activity_2")
        self.assertEqual(len(self.request("GET", "/products", 200).json()), 3)
        low = self.request("GET", "/products?category=accessories&low_stock=true", 200).json()
        self.assertEqual([row["product_id"] for row in low], ["202"])
        self.assertEqual(len(self.request("GET", "/products?low_stock=false", 200).json()), 2)
        payload = {"product_name": "Webcam", "category": "Accessories", "unit_price": 2200.25, "quantity": 10, "reorder_level": 3}
        created = self.request("POST", "/products", 201, json=payload).json()
        product_id = created["product_id"]
        path = "/products/" + product_id
        self.request("POST", "/products", 409, json={**payload, "product_name": "WEBCAM"})
        self.request("POST", "/products", 422, json={**payload, "product_name": "Other", "quantity": -1})
        self.request("POST", "/products", 422, json={**payload, "product_name": "Other", "unit_price": 1.234})
        sale = self.request("POST", path + "/sell", 200, json={"quantity": 3}).json()
        self.assertEqual(sale, {"product_id": product_id, "sold_quantity": 3, "remaining_quantity": 7, "total_amount": 6600.75})
        before = self.csv_path.read_bytes()
        self.request("POST", path + "/sell", 409, json={"quantity": 8})
        self.assertEqual(self.csv_path.read_bytes(), before)
        self.request("POST", path + "/sell", 422, json={"quantity": 0})
        self.assertEqual(self.request("POST", path + "/restock", 200, json={"quantity": 10}).json()["new_quantity"], 17)
        replacement = {"product_name": "Webcam HD", "category": "Cameras", "unit_price": 2500, "quantity": 2, "reorder_level": 1}
        self.assertEqual(self.request("PUT", path, 200, json=replacement).json(), {"product_id": product_id, **replacement})
        updated = self.request("PATCH", path, 200, json={"unit_price": 2400}).json()
        self.assertEqual(updated, {"product_id": product_id, **replacement, "unit_price": 2400})
        self.request("PATCH", path, 422, json={"quantity": None})
        self.request("PATCH", path, 409, json={"product_name": "keyboard"})
        self.request("DELETE", path, 409)
        self.restart()
        self.assertEqual(self.request("GET", path, 200).json(), updated)
        self.request("PATCH", path, 200, json={"quantity": 0})
        self.request("DELETE", path, 204)
        self.request("GET", path, 404)
        self.restart()
        self.request("GET", path, 404)
        new_id = self.request("POST", "/products", 201, json=payload).json()["product_id"]
        self.assertNotEqual(product_id, new_id)
        self.request("GET", "/products/missing", 404)

    def test_csv_creation_and_header_after_deleting_every_row(self):
        for activity, collection, header in [
            ("activity_1", "/enrollments", ["enrollment_id", "student_name", "email", "course", "fee_paid", "status"]),
            ("activity_2", "/products", ["product_id", "product_name", "category", "unit_price", "quantity", "reorder_level"]),
        ]:
            with self.subTest(activity=activity):
                self.start(activity, copy_csv=False)
                self.assertEqual(self.rows(), (header, []))
                if activity == "activity_1":
                    payload = {"student_name": "A", "email": "a@example.com", "course": "Python", "fee_paid": 0}
                    key = "enrollment_id"
                else:
                    payload = {"product_name": "A", "category": "B", "unit_price": 1, "quantity": 0, "reorder_level": 0}
                    key = "product_id"
                identifier = self.request("POST", collection, 201, json=payload).json()[key]
                self.request("DELETE", f"{collection}/{identifier}", 204)
                self.assertEqual(self.rows(), (header, []))
                self.restart()
                self.assertEqual(self.rows(), (header, []))


if __name__ == "__main__":
    unittest.main(verbosity=2)
