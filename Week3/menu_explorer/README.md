# Menu Explorer

A responsive recipe search page built with HTML, CSS, and strict TypeScript, plus a small FastAPI menu API. Recipe data comes from TheMealDB’s public test API.

## Run the project

Open a terminal in this folder and install/build the browser app:

```powershell
npm install
npm run build
npm test
python -m http.server 8080
```

Open <http://localhost:8080>. In a second terminal, start the API:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

The API docs are at <http://127.0.0.1:8000/docs>. Saved items remain available while the backend process is running; restart it to clear its in-memory menu.

## Screenshot

![Menu Explorer with a Chicken Handi result](./menu-explorer-submit.png)
