# Week 1 Day 2: FastAPI CSV homework

Two independent APIs use separate CSV files: course enrollments in
`activity_1` and inventory in `activity_2`.

## Setup

From the `fde-week1` project folder in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install -r ".\Assignments\Week1 day2\requirements.txt"
```

For a fresh checkout, first create a virtual environment with
`python -m venv .venv`.

## Run

From the project folder, start either API:

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir ".\Assignments\Week1 day2\activity_1" --port 8000 --reload
```

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir ".\Assignments\Week1 day2\activity_2" --port 8001 --reload
```

Open the relevant Swagger page: http://127.0.0.1:8000/docs for enrollments
or http://127.0.0.1:8001/docs for inventory. Stop a server with Ctrl+C.
POST, PUT, PATCH and DELETE requests in Swagger modify that app's CSV.

## Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/enrollments` | List; optional `course`, `status`, `search` filters |
| GET | `/enrollments/{enrollment_id}` | Get one enrollment |
| POST | `/enrollments` | Create an active enrollment |
| PUT / PATCH | `/enrollments/{enrollment_id}` | Replace / partially update |
| DELETE | `/enrollments/{enrollment_id}` | Delete an enrollment |
| GET | `/products` | List; optional `category`, `low_stock` filters |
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

## Tests and evidence

Run the automated HTTP tests from the project folder:

```powershell
.\.venv\Scripts\python.exe ".\Assignments\Week1 day2\test_assignments.py"
```

The tests run real servers against temporary CSV copies. They cover successful
and rejected requests, filters, updates, stock changes, deletion, headers and
persistence after restarts without changing the sample files. The screenshots
`enrollment-success.png`, `enrollment-not-found.png`, `inventory-success.png`
and `inventory-not-found.png` show successful and rejected Swagger requests.

## CSV design

CSV files are created with headers on startup if missing. `DictReader` loads
records, numeric fields are converted for calculations and responses, and
`DictWriter` saves updates through a temporary file before replacement.
New IDs are UUID strings; the supplied numeric sample IDs remain strings.
UUIDs avoid relying on a counter or reusing a deleted numeric ID. Product
prices use `Decimal` for calculations.

Each app uses an in-process lock to serialize its own requests. CSV does not
provide transaction or locking guarantees across multiple server processes or
external editors. For production, use coordinated file locking or a
transactional database instead of CSV.
