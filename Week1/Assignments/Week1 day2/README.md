# Week 1 Day 2: FastAPI CSV homework

Two independent APIs use separate CSV files: course enrollments in
`activity_1` and inventory in `activity_2`.

## Setup

Requires Python 3.10 or later. In PowerShell, from this folder
(`Week1\Assignments\Week1 day2`), create a virtual environment and install
the dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

On macOS/Linux, activate with `source .venv/bin/activate` instead.

## Run

With the virtual environment active, run each activity from its own folder.

Activity 1 (enrollments) on port 8000:

```powershell
cd activity_1
uvicorn main:app --reload
```

Activity 2 (inventory) on port 8001, in a second terminal:

```powershell
cd activity_2
uvicorn main:app --reload --port 8001
```

Open the relevant Swagger page: http://127.0.0.1:8000/docs for enrollments
or http://127.0.0.1:8001/docs for inventory. Stop a server with Ctrl+C.
POST, PUT, PATCH and DELETE requests in Swagger modify that app's CSV.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/enrollments` | List; optional `course`, `status`, `search` filters, `skip`/`limit` pagination |
| GET | `/enrollments/{enrollment_id}` | Get one enrollment |
| POST | `/enrollments` | Create an active enrollment |
| PUT / PATCH | `/enrollments/{enrollment_id}` | Replace / partially update |
| DELETE | `/enrollments/{enrollment_id}` | Delete an enrollment |
| GET | `/products` | List; optional `category`, `low_stock` filters, `skip`/`limit` pagination |
| GET | `/products/{product_id}` | Get one product |
| POST | `/products` | Create a product |
| PUT / PATCH | `/products/{product_id}` | Replace / partially update |
| DELETE | `/products/{product_id}` | Delete a product with zero stock |
| POST | `/products/{product_id}/sell` | Sell `{"quantity": 3}` units |
| POST | `/products/{product_id}/restock` | Add `{"quantity": 10}` units |

Example enrollment:

```json
{"student_name":"Divya","email":"divya@example.com","course":"FastAPI","fee_paid":5000}
```

Example product:

```json
{"product_name":"Webcam","category":"Accessories","unit_price":2200,"quantity":10,"reorder_level":3}
```

### Pagination

Both list endpoints accept optional `skip` (records to skip, default 0) and
`limit` (maximum records, at least 1) query parameters. They apply after the
filters, so `GET /products?low_stock=false&skip=1&limit=1` returns the second
product that is not low stock. Without them the full list is returned.

## Tests and evidence

With the virtual environment active, run every test from this folder (no
server needs to be running):

```powershell
python -m pytest -v
```

There are two suites:

- `test_api_pytest.py`: 28 fast in-process tests using pytest and FastAPI's
  `TestClient`. They cover every business rule, PUT versus PATCH, sell and
  restock, conditional delete, pagination, CSV creation, and two concurrency
  tests (see below).
- `test_assignments.py`: 3 end-to-end tests that start real uvicorn servers
  and restart them to prove the data persists. It can also be run on its own
  with `python test_assignments.py`.

The tests run real servers against temporary copies of the CSV files, so they
never change the committed data. They expect each CSV to hold only the three
sample rows. If you add records through Swagger, restore the files before
running the tests with `git checkout -- activity_1/enrollments.csv activity_2/inventory.csv`.
They cover successful and rejected requests, filters, updates, stock changes,
deletion, headers and persistence after restarts. The screenshots
`enrollment-success.png`, `enrollment-not-found.png`, `inventory-success.png`
and `inventory-not-found.png` show successful and rejected Swagger requests.

[`test_evidence.md`](test_evidence.md) records every minimum test scenario from
the assignment: 39 HTTP requests covering successful and rejected requests, each
with its request, status code and response, plus the CSV contents before the
run, before a server restart and at the end. Regenerate it with:

```powershell
python generate_evidence.py
```

Like the tests, it runs on temporary CSV copies and does not change the sample
data.

## CSV design

CSV files are created with headers on startup if missing. `DictReader` loads
records, numeric fields are converted for calculations and responses, and
`DictWriter` saves updates through a temporary file before replacement.
New IDs are UUID strings; the supplied numeric sample IDs remain strings.
UUIDs avoid relying on a counter or reusing a deleted numeric ID. Product
prices use `Decimal` for calculations.

### Simultaneous writes

The endpoints are synchronous, so FastAPI runs them on a pool of worker
threads and several requests can run at the same moment. Without protection,
two sales could both read a quantity of 1, both pass the stock check and both
write 0, selling a unit that doesn't exist, or one request's rewrite of the
file could erase another's new row.

Each app guards every read-check-write sequence with one lock, so requests
that touch the CSV run one after another, and each one sees the result of the
previous one. Writing to a temporary file and replacing the original with
`os.replace` means a crash mid-write can't leave a half-written CSV.
`test_api_pytest.py` demonstrates this: 40 one-unit sales sent at once for a
product with 15 in stock give exactly 15 successes and 25 rejections and leave
the CSV at 0, and 30 simultaneous enrollments all get saved with unique IDs.

### Limitation and production approach

The lock only works inside one server process. CSV gives no transaction or
locking guarantees, so running several uvicorn workers or servers, or editing
the file by hand while the API runs, could still lose updates. In production
I would move the data to a transactional database such as PostgreSQL (or
SQLite for a single machine) and rely on its transactions and row locks. If CSV
had to stay, a cross-process file lock (for example the `filelock` package)
around each read-modify-write would be the minimum.
