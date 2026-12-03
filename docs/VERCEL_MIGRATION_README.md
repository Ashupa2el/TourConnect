# India Tourism Explorer — Vercel migration starter

This migration adds a **Next.js frontend** and a **FastAPI backend** alongside the existing Streamlit project. It does not replace `app.py`, the current Streamlit UI, or the original ML modules.

## What is included

```text
Tourism_India/
├── app.py                         # Existing Streamlit app (unchanged)
├── src/                           # Existing Python core (source of truth)
├── data/                          # Local-only CSV datasets (not in Git)
├── frontend/                      # New Next.js App Router website
│   ├── app/
│   ├── lib/api.js
│   └── package.json
├── backend/                       # New FastAPI app for Vercel
│   ├── app.py                      # Vercel FastAPI entrypoint
│   ├── main.py                     # API routes and data loading
│   ├── requirements.txt
│   └── tourism_core/               # Synchronized copy of the existing src/ helpers
└── scripts/sync_api_core.py        # Keeps backend helpers in sync with src/
```

## Important data boundary

The migration ZIP deliberately **does not include** `attractions_clean.csv`, `hotels_master_cleaned.csv`, or `travel_services_clean.csv`. Those files remain on your Windows machine and remain excluded from GitHub. The API returns HTTP 503 with a clear `tourism_data_not_configured` response when those files are not available; it never fabricates records.

Before production deployment, we need to choose a private dataset store and verify the reuse terms of each source. The hotel files contain historical third-party platform snapshots; the data-source document explicitly says to check original licences and attribution requirements before redistributing them. Do not upload those CSVs to a public bucket or commit them to GitHub.

## 1. Local setup — Windows PowerShell

Keep your current Streamlit environment and app as they are. Use a separate backend environment:

```powershell
cd "D:\Applications\India_Tourism_ML_Project\backend"

py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

$env:TOURISM_DATA_DIR = "..\data"
$env:CORS_ORIGINS = "http://localhost:3000"
.\.venv\Scripts\python.exe -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

API health: `http://localhost:8000/health`

Interactive API docs: `http://localhost:8000/docs`

Data readiness: `http://localhost:8000/api/v1/readiness`

In a second PowerShell window:

```powershell
cd "D:\Applications\India_Tourism_ML_Project\frontend"
Copy-Item .env.example .env.local
npm install
npm run dev
```

Website: `http://localhost:3000`

The Next.js app expects the API at `http://localhost:8000/api/v1` unless `NEXT_PUBLIC_API_BASE_URL` is changed in `.env.local`. Use Node.js 20.9 or newer for the frontend (Node.js 22 LTS is a sensible local choice). After `npm install`, run `npm run build` before creating the Vercel project.

## 2. API endpoints

- `GET /health` — API process health; does not require CSV files.
- `GET /api/v1/readiness` — tells the frontend whether all three CSVs are present.
- `GET /api/v1/overview` — dataset counts and source-price coverage.
- `GET /api/v1/catalog` — states, cities, interests, attraction types and visit-time options.
- `GET /api/v1/destinations` — destination list grouped from actual attraction rows.
- `GET /api/v1/destinations/{state}/{city}` — destination metrics and matching directory counts.
- `POST /api/v1/recommendations` — calls the existing TF-IDF/cosine-similarity recommender.
- `POST /api/v1/itinerary` — calls the existing draft itinerary helper.
- `GET /api/v1/hotels` — calls the existing historical hotel filter helper.
- `GET /api/v1/providers` — filters the historical tourism-provider directory.
- `GET /api/v1/photos/curated` and `/api/v1/photos/gallery` — return attributed Commons photo metadata.
- `GET /api/v1/weather` — calls the current Open-Meteo integration.

The itinerary endpoint does not calculate routes, distances, opening hours or travel times. Hotel prices are historical, not live booking prices. Service provider status is not independently verified.

## 3. Keep the API core synchronized

The API deploys from its own Vercel Root Directory (`backend`), so its required helper modules are copied into `backend/tourism_core`. The canonical source is still the existing repository `src/` folder.

After editing any shared core module, run from the repository root:

```powershell
.\.venv\Scripts\python.exe scripts\sync_api_core.py
```

Then run the core-sync and API tests:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend\tests -v
```

## 5. Vercel projects — preview only for now

This repository is a monorepo with two separately deployable Vercel projects. Vercel documents creating one project per application and setting each project's Root Directory to its app folder.

### Frontend project

- Import `Ashupa2el/Tourism_India`.
- Project name: `tourism-india-web` (or your preferred name).
- Framework preset: Next.js.
- Root Directory: `frontend`.
- Environment variable: `NEXT_PUBLIC_API_BASE_URL=https://YOUR-API-PROJECT.vercel.app/api/v1`.

### Backend project

- Import the same repository again as a second Vercel project.
- Project name: `tourism-india-api`.
- Framework preset: Python / FastAPI (or auto-detect).
- Root Directory: `backend`.
- Set `CORS_ORIGINS` to the frontend's production origin once known.
- The FastAPI entrypoint is `backend/app.py`.
- Keep the Python runtime's supported version aligned with `backend/.python-version`.

Vercel supports Next.js and FastAPI separately and supports multiple Vercel projects from the same Git repository. See `docs/VERCEL_SETUP.md` for source links and detailed configuration.

### Production blocker: data storage

The API project does not contain the three CSV files, and Vercel functions do not provide a persistent local disk for our historical datasets. We must provision a private storage/database integration (and confirm the dataset licences) before setting production `TOURISM_DATA_DIR` or exposing hotel/provider records. Until then, the frontend can be previewed, and API `/health` can work, but dataset-backed screens will show an honest unavailable state.

## 6. Existing Streamlit project

Keep running the existing project using:

```powershell
cd "D:\Applications\India_Tourism_ML_Project"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The migration does not modify that app. Keep its v1.18 commit as the current stable release until the new site passes acceptance tests.
