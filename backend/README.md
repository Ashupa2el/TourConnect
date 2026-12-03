# FastAPI backend

The API wraps the existing tourism Python helpers: TF-IDF/cosine recommendations, historical hotel filters, destination metrics, itinerary drafts and Commons photo metadata.

## Local run (PowerShell)

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:TOURISM_DATA_SOURCE = "local"
$env:TOURISM_DATA_DIR = "..\data"
$env:CORS_ORIGINS = "http://localhost:3000"
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000
```

## Production data

Production uses Vercel Private Blob. Create and connect a **Private** Blob store to `india-tourism-api`, upload the three approved CSVs with `scripts/upload_tourism_data.py`, and set `TOURISM_DATA_SOURCE=blob` plus `TOURISM_BLOB_PREFIX=tourism-data` in Vercel. Follow [`docs/VERCEL_PRIVATE_DATA_SETUP.md`](../docs/VERCEL_PRIVATE_DATA_SETUP.md) for the full PowerShell workflow.

The backend uses the connected store's Vercel OIDC credentials. Do not commit CSVs, `.env.local`, Blob tokens or OIDC tokens. DataFrame loading is cached per warm function process.
