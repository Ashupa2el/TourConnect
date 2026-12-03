"""Validate and upload the approved tourism CSV snapshots to private Vercel Blob."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from vercel import blob

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_PREFIX = "tourism-data"

REQUIRED_COLUMNS = {
    "attractions_clean.csv": {
        "attraction_id", "attraction_name", "city", "state", "attraction_type", "significance"
    },
    "hotels_master_cleaned.csv": {
        "Hotel_ID", "Hotel_Name", "City", "State", "Source_Platform", "Rating_5_Scale"
    },
    "travel_services_clean.csv": {
        "service_id", "provider_name", "service_type", "city", "state"
    },
}
MAX_FILE_BYTES = 100 * 1024 * 1024


def validate_csv(path: Path, required_columns: set[str]) -> tuple[int, str]:
    if not path.is_file():
        raise FileNotFoundError(f"Required dataset not found: {path}")
    size = path.stat().st_size
    if size <= 0:
        raise ValueError(f"Dataset is empty: {path.name}")
    if size > MAX_FILE_BYTES:
        raise ValueError(f"Dataset exceeds the 100 MiB safety limit: {path.name}")
    header = set(pd.read_csv(path, nrows=0).columns)
    missing = required_columns - header
    if missing:
        raise ValueError(f"{path.name} is missing required columns: {sorted(missing)}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return size, digest


async def upload_all(data_dir: Path, prefix: str, overwrite: bool) -> None:
    if not (os.getenv("BLOB_STORE_ID") or os.getenv("BLOB_READ_WRITE_TOKEN") or os.getenv("VERCEL_BLOB_READ_WRITE_TOKEN")):
        raise RuntimeError(
            "No Vercel Blob credentials found. Link the backend project and run 'vercel env pull .env.local'."
        )

    prefix = prefix.strip("/").strip()
    for filename, required in REQUIRED_COLUMNS.items():
        local_path = data_dir / filename
        size, digest = validate_csv(local_path, required)
        pathname = f"{prefix}/{filename}" if prefix else filename
        payload = local_path.read_bytes()

        uploaded = await blob.put_blob(
            pathname,
            payload,
            access="private",
            content_type="text/csv; charset=utf-8",
            allow_overwrite=overwrite,
        )
        metadata = await blob.head_blob(uploaded.pathname)
        if metadata.size != size:
            raise RuntimeError(
                f"Upload verification failed for {filename}: local={size}, remote={metadata.size}."
            )

        print(
            f"Uploaded and verified: {filename} | {size:,} bytes | "
            f"sha256={digest} | private pathname={uploaded.pathname}"
        )


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument("--prefix", default=os.getenv("TOURISM_BLOB_PREFIX", DEFAULT_PREFIX))
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing blobs at the fixed dataset pathnames.",
    )
    args = parser.parse_args()

    env_file = BACKEND_DIR / ".env.local"
    load_dotenv(env_file, override=False)
    await upload_all(args.data_dir.expanduser().resolve(), args.prefix, args.overwrite)


if __name__ == "__main__":
    asyncio.run(main())
