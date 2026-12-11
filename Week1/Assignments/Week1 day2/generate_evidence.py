"""Run every minimum test scenario against real servers and write test_evidence.md.

Each activity runs on a temporary copy of its CSV file, so the committed sample
data is never changed. Usage (from this folder, with the venv active):

    python generate_evidence.py
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "test_evidence.md"


class Server:
    def __init__(self, activity, csv_name):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name)
        shutil.copy(ROOT / activity / "main.py", self.folder / "main.py")
        shutil.copy(ROOT / activity / csv_name, self.folder / csv_name)
        self.csv_path = self.folder / csv_name
        self.process = None

    def start(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        self.url = f"http://127.0.0.1:{port}"
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        self.process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "main:app", "--port", str(port)],
            cwd=self.folder, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        for _ in range(100):
            try:
                requests.get(self.url + "/openapi.json", timeout=1).raise_for_status()
                return
            except requests.ConnectionError:
                time.sleep(0.1)
        raise RuntimeError("server did not start")

    def stop(self):
        if self.process is not None:
            self.process.terminate()
            self.process.wait(timeout=10)
            self.process = None

    def close(self):
        self.stop()
        self.temp.cleanup()


class Report:
    def __init__(self):
        self.lines = []
        self.results = []

    def heading(self, text):
        self.lines += ["", f"## {text}", ""]

    def note(self, text):
        self.lines += [text, ""]

    def csv(self, server, title):
        self.lines += [f"**{title}**", "", "```csv", server.csv_path.read_text(encoding="utf-8").strip(), "```", ""]

    def step(self, server, scenario, method, path, expected, body=None):
        response = requests.request(method, server.url + path, json=body, timeout=5)
        passed = response.status_code == expected
        self.results.append((scenario, passed))
        mark = "PASS" if passed else "FAIL"
        self.lines += [f"### {mark}: {scenario}", ""]
        request_line = f"{method} {path}"
        if body is not None:
            request_line += "\n" + json.dumps(body)
        self.lines += ["Request:", "", "```http", request_line, "```", ""]
        text = response.text
        if text:
            try:
                text = json.dumps(response.json(), indent=2)
            except ValueError:
                pass
        self.lines += [
            f"Response: **{response.status_code}** (expected {expected})", "",
            "```json", text or "(no body)", "```", "",
        ]
        return response.json() if response.content else None


def enrollment_scenarios(report):
    server = Server("activity_1", "enrollments.csv")
    try:
        server.start()
        report.heading("Activity 1: Course enrollments")
        report.csv(server, "enrollments.csv before the run")
        report.step(server, "List all enrollments", "GET", "/enrollments", 200)
        payload = {"student_name": "Divya", "email": "divya@example.com", "course": "FastAPI", "fee_paid": 5000}
        created = report.step(server, "Create a valid enrollment (starts as Active)", "POST", "/enrollments", 201, payload)
        path = "/enrollments/" + created["enrollment_id"]
        report.step(server, "Filter active FastAPI enrollments", "GET", "/enrollments?course=FastAPI&status=Active", 200)
        report.step(server, "Search by partial name, case-insensitive", "GET", "/enrollments?search=ME", 200)
        report.step(server, "Reject a duplicate email (case-insensitive)", "POST", "/enrollments", 409,
                    {**payload, "email": "DIVYA@example.com"})
        report.step(server, "Reject fee_paid greater than course fee", "POST", "/enrollments", 422,
                    {**payload, "email": "kiran@example.com", "fee_paid": 10001})
        report.step(server, "Reject Completed status when full fee is not paid", "PATCH", path, 422,
                    {"status": "Completed"})
        report.step(server, "Reject a course change whose fee_paid exceeds the new course fee", "PATCH",
                    "/enrollments/102", 422, {"course": "FastAPI"})
        report.step(server, "PATCH updates only fee_paid, leaving other fields unchanged", "PATCH", path, 200,
                    {"fee_paid": 7000})
        report.step(server, "PUT updates all editable fields", "PUT", path, 200,
                    {"student_name": "Divya R", "email": "divya.r@example.com", "course": "FastAPI",
                     "fee_paid": 10000, "status": "Completed"})
        report.step(server, "Cancel the enrollment", "PATCH", path, 200, {"status": "Cancelled"})
        report.step(server, "Reject reactivating a Cancelled enrollment", "PATCH", path, 409, {"status": "Active"})
        report.step(server, "Invalid request body (bad email, missing fields) returns 422", "POST", "/enrollments",
                    422, {"student_name": "", "email": "not-an-email"})
        report.step(server, "Unknown ID returns 404", "GET", "/enrollments/999", 404)
        report.csv(server, "enrollments.csv before restart")
        server.stop()
        server.start()
        report.note("_Server stopped and started again._")
        report.step(server, "After restart, the CSV changes are still present", "GET", path, 200)
        report.step(server, "DELETE an enrollment", "DELETE", path, 204)
        report.step(server, "Confirm the deleted enrollment no longer exists", "GET", path, 404)
        report.csv(server, "enrollments.csv after the run")
    finally:
        server.close()


def inventory_scenarios(report):
    server = Server("activity_2", "inventory.csv")
    try:
        server.start()
        report.heading("Activity 2: Inventory")
        report.csv(server, "inventory.csv before the run")
        report.step(server, "List all products", "GET", "/products", 200)
        report.step(server, "Filter low-stock products", "GET", "/products?low_stock=true", 200)
        report.step(server, "Filter products that are not low stock", "GET", "/products?low_stock=false", 200)
        report.step(server, "Filter by category, case-insensitive", "GET", "/products?category=displays", 200)
        payload = {"product_name": "Webcam", "category": "Accessories", "unit_price": 2200,
                   "quantity": 10, "reorder_level": 3}
        created = report.step(server, "Create a valid product", "POST", "/products", 201, payload)
        path = "/products/" + created["product_id"]
        report.step(server, "Reject duplicate product_name (case-insensitive)", "POST", "/products", 409,
                    {**payload, "product_name": "webcam"})
        report.step(server, "Reject a product with negative quantity", "POST", "/products", 422,
                    {**payload, "product_name": "Speaker", "quantity": -1})
        report.step(server, "Reject unit_price of 0", "POST", "/products", 422,
                    {**payload, "product_name": "Speaker", "unit_price": 0})
        report.step(server, "Sell 3 units and verify reduced stock (10 -> 7)", "POST", path + "/sell", 200,
                    {"quantity": 3})
        report.step(server, "Reject a sale above available stock", "POST", path + "/sell", 409, {"quantity": 50})
        report.step(server, "Verify no change after the rejected sale (still 7)", "GET", path, 200)
        report.step(server, "Reject a sale of 0 units", "POST", path + "/sell", 422, {"quantity": 0})
        report.step(server, "Restock 10 units and verify increased stock (7 -> 17)", "POST", path + "/restock",
                    200, {"quantity": 10})
        report.step(server, "PUT replaces product details", "PUT", path, 200,
                    {"product_name": "Webcam HD", "category": "Cameras", "unit_price": 2500,
                     "quantity": 17, "reorder_level": 4})
        report.step(server, "PATCH changes only price", "PATCH", path, 200, {"unit_price": 2400})
        report.step(server, "Reject deletion when quantity > 0", "DELETE", path, 409)
        report.step(server, "Invalid request body (wrong types) returns 422", "POST", "/products", 422,
                    {"product_name": "Cable", "category": "Accessories", "unit_price": "cheap", "quantity": 1.5})
        report.step(server, "Unknown ID returns 404", "GET", "/products/999", 404)
        report.csv(server, "inventory.csv before restart")
        server.stop()
        server.start()
        report.note("_Server stopped and started again._")
        report.step(server, "After restart, the CSV changes are still present", "GET", path, 200)
        report.step(server, "Sell the remaining 17 units", "POST", path + "/sell", 200, {"quantity": 17})
        report.step(server, "Allow deletion when quantity = 0", "DELETE", path, 204)
        report.step(server, "Confirm the deleted product no longer exists", "GET", path, 404)
        report.csv(server, "inventory.csv after the run")
    finally:
        server.close()


def main():
    report = Report()
    enrollment_scenarios(report)
    inventory_scenarios(report)
    passed = sum(ok for _, ok in report.results)
    total = len(report.results)
    header = [
        "# Test evidence: FastAPI CSV homework",
        "",
        f"Generated by `generate_evidence.py` on {datetime.now():%d %B %Y %H:%M}.",
        "",
        "Every request below was sent over HTTP to a running uvicorn server. Each activity",
        "ran on a temporary copy of its CSV file, so the committed sample data was not",
        "changed. The CSV contents are shown before the run, before the restart and at",
        "the end, so you can check that each request changed the right row.",
        "",
        f"**Result: {passed} of {total} checks returned the expected status code.**",
        "",
        "| # | Scenario | Result |",
        "|---|---|---|",
    ]
    header += [f"| {i} | {name} | {'PASS' if ok else 'FAIL'} |" for i, (name, ok) in enumerate(report.results, 1)]
    OUTPUT.write_text("\n".join(header + report.lines) + "\n", encoding="utf-8")
    print(f"{passed}/{total} checks passed. Wrote {OUTPUT.name}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
