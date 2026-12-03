# FastAPI backend

This API wraps the existing tourism Python helpers: TF-IDF/cosine recommendations, historical hotel filters, destination metrics, itinerary drafts and Commons photo metadata.

## Local run (PowerShell)

The commands below use Python 3.13, matching the current Windows development environment.

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:TOURISM_DATA_DIR = "..\data"
$env:CORS_ORIGINS = "http://localhost:3000"
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
```

- Health: `http://localhost:8000/health`
- Readiness: `http://localhost:8000/api/v1/readiness`
- Swagger docs: `http://localhost:8000/docs`

The API requires the three local CSV files under `TOURISM_DATA_DIR`. They are not included in this migration package.

## Vercel

Set the Vercel project's Root Directory to `backend`. Vercel's FastAPI entrypoint is `app.py` and its `app` export. Set `CORS_ORIGINS` to the Next.js site's origin. Do not point `TOURISM_DATA_DIR` to a Windows path; provision an approved private data store first.
