"""In-process API tests using pytest and FastAPI's TestClient.

Each test points the app at a temporary copy of the sample CSV, so the committed
files are never changed. Run from this folder: python -m pytest test_api_pytest.py -v
"""
import csv
import importlib.util
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


ROOT = Path(__file__).resolve().parent


def load_app(activity, module_name):
    spec = importlib.util.spec_from_file_location(module_name, ROOT / activity / "main.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


enrollments_app = load_app("activity_1", "enrollments_main")
inventory_app = load_app("activity_2", "inventory_main")


def make_client(module, csv_name, tmp_path, monkeypatch, copy_sample=True):
    csv_path = tmp_path / csv_name
    if copy_sample:
        shutil.copy(ROOT / module.CSV_PATH.parent.name / csv_name, csv_path)
    monkeypatch.setattr(module, "CSV_PATH", csv_path)
    return TestClient(module.app), csv_path


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        return reader.fieldnames, list(reader)


@pytest.fixture
def enrollments(tmp_path, monkeypatch):
    client, csv_path = make_client(enrollments_app, "enrollments.csv", tmp_path, monkeypatch)
    with client:
        yield client, csv_path


@pytest.fixture
def inventory(tmp_path, monkeypatch):
    client, csv_path = make_client(inventory_app, "inventory.csv", tmp_path, monkeypatch)
    with client:
        yield client, csv_path


NEW_ENROLLMENT = {"student_name": "Divya", "email": "divya@example.com", "course": "FastAPI", "fee_paid": 5000}
NEW_PRODUCT = {"product_name": "Webcam", "category": "Accessories", "unit_price": 2200, "quantity": 10,
               "reorder_level": 3}


# ---------- Activity 1: enrollments ----------

def test_list_and_combined_filters(enrollments):
    client, _ = enrollments
    assert len(client.get("/enrollments").json()) == 3
    rows = client.get("/enrollments", params={"course": "FastAPI", "status": "Completed", "search": "rav"}).json()
    assert [row["enrollment_id"] for row in rows] == ["103"]
    assert client.get("/enrollments", params={"course": "FastAPI", "status": "Active"}).json() == []


def test_create_starts_active_and_is_saved(enrollments):
    client, csv_path = enrollments
    response = client.post("/enrollments", json=NEW_ENROLLMENT)
    assert response.status_code == 201
    created = response.json()
    assert created["status"] == "Active"
    _, rows = read_csv(csv_path)
    assert rows[-1] == {**{k: str(v) for k, v in created.items()}}


@pytest.mark.parametrize("change, status", [
    ({"email": "ARUN@example.com"}, 409),
    ({"fee_paid": 10001}, 422),
    ({"fee_paid": -1}, 422),
    ({"course": "Java"}, 422),
    ({"student_name": "  "}, 422),
    ({"email": "not-an-email"}, 422),
])
def test_create_rejections_do_not_change_csv(enrollments, change, status):
    client, csv_path = enrollments
    before = csv_path.read_bytes()
    assert client.post("/enrollments", json={**NEW_ENROLLMENT, **change}).status_code == status
    assert csv_path.read_bytes() == before


def test_status_rules(enrollments):
    client, _ = enrollments
    path = "/enrollments/" + client.post("/enrollments", json=NEW_ENROLLMENT).json()["enrollment_id"]
    assert client.patch(path, json={"status": "Completed"}).status_code == 422
    assert client.patch(path, json={"fee_paid": 10000, "status": "Completed"}).status_code == 200
    assert client.patch(path, json={"status": "Cancelled"}).status_code == 200
    assert client.patch(path, json={"status": "Active"}).status_code == 409
    assert client.patch(path, json={"status": "Completed"}).status_code == 409


def test_patch_course_change_checks_new_fee(enrollments):
    client, _ = enrollments
    # Meena paid 15000 for Playwright; FastAPI costs only 10000.
    assert client.patch("/enrollments/102", json={"course": "FastAPI"}).status_code == 422
    assert client.patch("/enrollments/102", json={"course": "FastAPI", "fee_paid": 9000}).status_code == 200


def test_put_versus_patch(enrollments):
    client, _ = enrollments
    before = client.get("/enrollments/101").json()
    assert client.patch("/enrollments/101", json={"fee_paid": 6000}).json() == {**before, "fee_paid": 6000}
    replacement = {"student_name": "Arun K", "email": "arun.k@example.com", "course": "Python",
                   "fee_paid": 12000, "status": "Completed"}
    assert client.put("/enrollments/101", json=replacement).json() == {"enrollment_id": "101", **replacement}
    assert client.put("/enrollments/101", json={"student_name": "Only name"}).status_code == 422


def test_delete_and_unknown_ids(enrollments):
    client, csv_path = enrollments
    assert client.delete("/enrollments/101").status_code == 204
    assert client.get("/enrollments/101").status_code == 404
    assert client.delete("/enrollments/101").status_code == 404
    assert client.put("/enrollments/999", json={**NEW_ENROLLMENT, "status": "Active"}).status_code == 404
    assert client.patch("/enrollments/999", json={"fee_paid": 1}).status_code == 404
    assert "101" not in [row["enrollment_id"] for row in read_csv(csv_path)[1]]


def test_enrollment_pagination(enrollments):
    client, _ = enrollments
    page = client.get("/enrollments", params={"skip": 1, "limit": 1}).json()
    assert [row["enrollment_id"] for row in page] == ["102"]
    assert client.get("/enrollments", params={"limit": 0}).status_code == 422
    assert client.get("/enrollments", params={"skip": -1}).status_code == 422


# ---------- Activity 2: inventory ----------

def test_product_filters(inventory):
    client, _ = inventory
    assert len(client.get("/products").json()) == 3
    assert [p["product_id"] for p in client.get("/products", params={"low_stock": "true"}).json()] == ["202"]
    assert [p["product_id"] for p in client.get("/products", params={"low_stock": "false"}).json()] == ["201", "203"]
    assert [p["product_id"] for p in client.get("/products", params={"category": "DISPLAYS"}).json()] == ["203"]


@pytest.mark.parametrize("change, status", [
    ({"product_name": "keyboard"}, 409),
    ({"quantity": -1}, 422),
    ({"reorder_level": -1}, 422),
    ({"unit_price": 0}, 422),
    ({"unit_price": 10.555}, 422),
    ({"category": ""}, 422),
])
def test_product_rejections_do_not_change_csv(inventory, change, status):
    client, csv_path = inventory
    before = csv_path.read_bytes()
    assert client.post("/products", json={**NEW_PRODUCT, **change}).status_code == status
    assert csv_path.read_bytes() == before


def test_sell_and_restock(inventory):
    client, csv_path = inventory
    sale = client.post("/products/201/sell", json={"quantity": 3}).json()
    assert sale == {"product_id": "201", "sold_quantity": 3, "remaining_quantity": 12, "total_amount": 2400.0}
    before = csv_path.read_bytes()
    assert client.post("/products/201/sell", json={"quantity": 13}).status_code == 409
    assert client.post("/products/201/sell", json={"quantity": 0}).status_code == 422
    assert csv_path.read_bytes() == before
    restock = client.post("/products/201/restock", json={"quantity": 10}).json()
    assert restock == {"product_id": "201", "added_quantity": 10, "new_quantity": 22}
    assert client.post("/products/999/restock", json={"quantity": 1}).status_code == 404


def test_product_put_versus_patch(inventory):
    client, _ = inventory
    replacement = {"product_name": "Keyboard Pro", "category": "Accessories", "unit_price": 1200.5,
                   "quantity": 9, "reorder_level": 2}
    assert client.put("/products/201", json=replacement).json() == {"product_id": "201", **replacement}
    assert client.patch("/products/201", json={"unit_price": 1100}).json() == {
        "product_id": "201", **replacement, "unit_price": 1100}


def test_conditional_delete(inventory):
    client, _ = inventory
    assert client.delete("/products/202").status_code == 409
    client.post("/products/202/sell", json={"quantity": 4})
    assert client.delete("/products/202").status_code == 204
    assert client.get("/products/202").status_code == 404


def test_product_pagination(inventory):
    client, _ = inventory
    assert [p["product_id"] for p in client.get("/products", params={"skip": 2}).json()] == ["203"]
    assert [p["product_id"] for p in client.get("/products", params={"limit": 2}).json()] == ["201", "202"]


# ---------- Both: CSV handling and concurrency ----------

@pytest.mark.parametrize("module, csv_name, header", [
    (enrollments_app, "enrollments.csv", ["enrollment_id", "student_name", "email", "course", "fee_paid", "status"]),
    (inventory_app, "inventory.csv", ["product_id", "product_name", "category", "unit_price", "quantity",
                                      "reorder_level"]),
])
def test_missing_csv_is_created_with_header(module, csv_name, header, tmp_path, monkeypatch):
    client, csv_path = make_client(module, csv_name, tmp_path, monkeypatch, copy_sample=False)
    with client:
        assert read_csv(csv_path) == (header, [])


def test_simultaneous_sales_never_oversell(inventory):
    """40 single-unit sales arrive at once for a product with 15 in stock.

    The endpoints are synchronous, so FastAPI runs them on worker threads in
    parallel. The app's lock makes each read-check-write step atomic: exactly 15
    sales succeed, the other 25 get 409, and the CSV ends at 0 rather than at a
    negative or lost-update value.
    """
    client, csv_path = inventory
    with ThreadPoolExecutor(max_workers=20) as pool:
        codes = list(pool.map(lambda _: client.post("/products/201/sell", json={"quantity": 1}).status_code,
                              range(40)))
    assert codes.count(200) == 15
    assert codes.count(409) == 25
    keyboard = next(row for row in read_csv(csv_path)[1] if row["product_id"] == "201")
    assert keyboard["quantity"] == "0"


def test_simultaneous_creates_get_unique_ids(enrollments):
    client, csv_path = enrollments
    payloads = [{**NEW_ENROLLMENT, "email": f"learner{i}@example.com"} for i in range(30)]
    with ThreadPoolExecutor(max_workers=15) as pool:
        responses = list(pool.map(lambda body: client.post("/enrollments", json=body), payloads))
    assert all(response.status_code == 201 for response in responses)
    _, rows = read_csv(csv_path)
    assert len(rows) == 33
    assert len({row["enrollment_id"] for row in rows}) == 33
