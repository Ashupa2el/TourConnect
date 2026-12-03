# Vercel setup — India Tourism Explorer

## Architecture

The Git repository hosts two Vercel projects:

1. `frontend/` — Next.js website.
2. `backend/` — FastAPI JSON API.

This lets each app use its own framework preset, dependencies and environment variables while sharing one Git history.

## Frontend project settings

| Setting | Value |
|---|---|
| Git repository | `Ashupa2el/Tourism_India` |
| Project name | `tourism-india-web` |
| Root Directory | `frontend` |
| Framework Preset | Next.js |
| Build command | `next build` (default) |
| Output directory | Default |
| Install command | `npm install` (default) |

Add environment variable:

```text
NEXT_PUBLIC_API_BASE_URL=https://YOUR-API-PROJECT.vercel.app/api/v1
```

Use the same value for Preview and Production only when the API URL is reachable in both environments. It can be different between Preview and Production.

## Backend project settings

| Setting | Value |
|---|---|
| Git repository | `Ashupa2el/Tourism_India` |
| Project name | `tourism-india-api` |
| Root Directory | `backend` |
| Framework Preset | Python / FastAPI (or auto-detect) |
| Entrypoint | `app.py` |
| Python version | `backend/.python-version` |

Add environment variable after the frontend URL is known:

```text
CORS_ORIGINS=https://YOUR-FRONTEND-PROJECT.vercel.app
```

Do not set `TOURISM_DATA_DIR` to a local Windows path on Vercel. That path does not exist in Vercel's build/runtime environment.

## Dataset storage is a production blocker

The original ZIP and Git repository exclude:

- `attractions_clean.csv`
- `hotels_master_cleaned.csv`
- `travel_services_clean.csv`

The data-source notes warn that source licence and attribution terms must be checked before redistribution. The hotel files are historical third-party platform snapshots. We must review the original terms before transferring them to any cloud data store or serving the records publicly.

A future storage adapter should use a private object store or managed database. Credentials must be stored in Vercel Environment Variables, never in source code or `NEXT_PUBLIC_*` variables. The current migration code intentionally supports local `TOURISM_DATA_DIR` only; it does not pretend that an external store has already been configured.

## Preview-first deployment sequence

1. Push the migration folders to a new GitHub commit after local tests.
2. Import the repo as `tourism-india-api`, Root Directory `backend`.
3. Confirm `https://.../health` returns `{"status":"ok", ...}`.
4. Confirm `/api/v1/readiness` clearly reports missing CSV files until private storage is provisioned.
5. Import the same repo as `tourism-india-web`, Root Directory `frontend`.
6. Set `NEXT_PUBLIC_API_BASE_URL` to the API preview URL and deploy a Preview.
7. Test navigation, appearance toggle, responsive layout, API error handling and the curated photo metadata route.
8. Only after licensing and data provisioning, configure the private data source and test recommendation/hotel/provider features end-to-end.
9. Promote to Production after the acceptance checklist passes.

## Official references checked 3 December 2026

- Vercel monorepos: https://vercel.com/docs/monorepos
- FastAPI on Vercel: https://vercel.com/docs/frameworks/backend/fastapi
- Vercel Python Runtime: https://vercel.com/docs/functions/runtimes/python
- Vercel services routing: https://vercel.com/docs/services/routing
- Next.js installation requirements: https://nextjs.org/docs/app/getting-started/installation
