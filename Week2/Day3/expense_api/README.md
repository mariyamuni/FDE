# Day 3: JSON expense API

This standalone version stores expenses in `data/expenses.json` instead
of PostgreSQL. Run from this folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python load_csv.py
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/docs. POST and DELETE update the JSON file;
running `load_csv.py` again resets it to the supplied CSV data. This
simple file-based version is intended for a single server process.
