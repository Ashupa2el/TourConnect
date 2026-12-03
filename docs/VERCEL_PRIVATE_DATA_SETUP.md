# Private tourism dataset storage (Vercel Blob)

This release adds private Blob reads to the FastAPI service and a one-time local uploader. Dataset contents remain out of GitHub and are never returned as direct Blob URLs.

## 1. Create and connect a private store

1. Open the Vercel dashboard and select the `india-tourism-api` project.
2. Open **Storage** → **Create Storage** → **Blob**.
3. Choose **Private** access. Do not choose Public; the store's access mode cannot be changed later.
4. Name it `india-tourism-private-data` and connect it to the `india-tourism-api` project. For this static, read-only catalogue, connect Production, Preview and Development so the local uploader can use the linked project's development OIDC credentials. If you prefer production-only data separation, create a separate development store/token for local uploads.
5. Confirm that Vercel has connected the store and provisioned `BLOB_STORE_ID` and the Vercel OIDC integration for the selected environments.

## 2. Apply the backend storage adapter

Merge the `backend` and `docs` folders from the patch ZIP into the repository root, replacing the specified files. Merge the `.gitignore` additions as well. The code preserves local CSV loading and uses private Blob only when `TOURISM_DATA_SOURCE=blob` or auto-detection selects Blob.

## 3. Link the local uploader to the backend Vercel project

Use a new PowerShell terminal:

```powershell
cd "D:\Applications\India_Tourism_ML_Project\backend"

# Link this folder to the existing API project, not the frontend project.
npx vercel link
```

Choose the existing team, choose **Link to existing project**, and select `india-tourism-api`.

Pull the linked project's development environment into a local-only file:

```powershell
npx vercel env pull .env.local --environment=development
```

The `.env.local` file must contain the Blob store connection values supplied by Vercel. Never paste its values into chat, GitHub, screenshots or source code. The repository ignore rules exclude it.

## 4. Install and upload the three local CSV files

```powershell
cd "D:\Applications\India_Tourism_ML_Project\backend"

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    py -3.13 -m venv .venv
}

.\.venv\Scripts\python.exe -m pip install -r requirements.txt

.\.venv\Scripts\python.exe scripts\upload_tourism_data.py --data-dir "..\data"
```

The uploader accepts only these fixed files:

- `attractions_clean.csv`
- `hotels_master_cleaned.csv`
- `travel_services_clean.csv`

It checks for the required headers and a non-empty file, uploads each as `private` under `tourism-data/`, and verifies the remote size using Blob metadata. Existing paths are not overwritten by default. To intentionally replace an approved snapshot, run with `--overwrite`.

The uploader prints only the pathname, size and SHA-256 checksum. It does not print credentials or a private delivery URL.

## 5. Configure production environment variables

In Vercel → `india-tourism-api` → **Settings** → **Environment Variables**, set these for **Production** (and Preview if you want preview deployments to use the same read-only catalogue):

| Key | Value |
|---|---|
| `TOURISM_DATA_SOURCE` | `blob` |
| `TOURISM_BLOB_PREFIX` | `tourism-data` |

The connected Blob store supplies the store ID and OIDC credentials. Do not manually create a public token unless the Vercel connection flow explicitly requires it. Do not add the CSV files or their contents as environment variables.

After the variables are saved, redeploy `india-tourism-api` from the latest commit containing this adapter.

## 6. Verify production

```powershell
$Base = "https://india-tourism-api.vercel.app"
Invoke-RestMethod "$Base/api/v1/readiness" | ConvertTo-Json -Depth 5
Invoke-RestMethod "$Base/api/v1/overview" | ConvertTo-Json -Depth 5
```

Expected readiness after successful deployment and upload:

```json
{
  "api_ready": true,
  "data_ready": true,
  "missing_files": [],
  "data_source": "blob",
  "records": {
    "attractions": 323,
    "hotels": 7645,
    "providers": 984
  }
}
```

The `records` values are expectations based on the project's existing data-quality report; the API response is the actual verification. If a file is missing, readiness lists its filename. If storage credentials or access fail, readiness reports `private_data_store_unavailable` without exposing credentials.

## Runtime behaviour

- FastAPI reads Blob objects with the official Vercel Python SDK and `access="private"`.
- The SDK uses the connected project's Vercel OIDC identity and store ID.
- The three CSVs are parsed to DataFrames and process-cached with `lru_cache`; they are not downloaded for every request in a warm function instance.
- Vercel Functions have a read-only filesystem except for temporary `/tmp` scratch space. This implementation reads the Blob response bytes directly and does not write dataset files to the function filesystem.
- A new/cold function instance may download the snapshots once again. This is acceptable for the current 14.2 MB total, but monitor Blob transfer and function cold-start performance.
- Public API endpoints return selected records/fields, not the CSV object or a private Blob URL.
