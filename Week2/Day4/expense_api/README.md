# Day 4: PostgreSQL expense API

Run these commands from this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python load_csv.py
```

In PostgreSQL, create `expensedb`, connect to it, and run `data/schema.sql`.
For example, in psql:

```sql
CREATE DATABASE expensedb;
\c expensedb
\i data/schema.sql
```

Copy `.env.example` to `.env` and set your PostgreSQL password. Never
submit `.env`. Then run:

```powershell
python seed_db.py
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/docs to exercise the API. Seeding again skips
existing IDs rather than replacing them. Run `python load_csv.py` again
if you need to regenerate the JSON input.
