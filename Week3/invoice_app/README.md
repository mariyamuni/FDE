# Invoice Manager

Invoice Manager is a responsive HTML, CSS, and strict TypeScript page backed by a FastAPI API.

## Run

In the `invoice_app` folder, install and build the frontend:

```powershell
npm install
npm run build
python -m http.server 8080
```

In a second terminal, start the API:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload --port 8001
```

Open <http://localhost:8080>. API documentation is available at <http://127.0.0.1:8001/docs>.

The backend is an in-memory demonstration; restarting it restores the seed invoices.
