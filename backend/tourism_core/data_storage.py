"""Local and private Vercel Blob storage access for tourism CSV snapshots."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable


class DataStorageError(RuntimeError):
    """Raised when a configured data store cannot be reached or authenticated."""


def _blob_credentials_configured() -> bool:
    return bool(
        os.getenv("BLOB_STORE_ID")
        or os.getenv("BLOB_READ_WRITE_TOKEN")
        or os.getenv("VERCEL_BLOB_READ_WRITE_TOKEN")
    )


def get_data_source(data_dir: Path, filenames: Iterable[str]) -> str:
    """Choose local files or private Blob; explicit env setting always wins."""
    requested = os.getenv("TOURISM_DATA_SOURCE", "auto").strip().lower()
    if requested in {"local", "blob"}:
        return requested
    if requested != "auto":
        raise DataStorageError("TOURISM_DATA_SOURCE must be 'auto', 'local', or 'blob'.")

    names = tuple(filenames)
    if names and all((data_dir / name).is_file() for name in names):
        return "local"
    if _blob_credentials_configured():
        return "blob"
    return "local"


def _blob_path(prefix: str, filename: str) -> str:
    clean_prefix = prefix.strip("/").strip()
    if not clean_prefix:
        return filename
    if ".." in clean_prefix.split("/"):
        raise DataStorageError("TOURISM_BLOB_PREFIX cannot contain parent-directory segments.")
    return f"{clean_prefix}/{filename}"


def read_dataset_bytes(
    *,
    filename: str,
    data_dir: Path,
    data_source: str,
    blob_prefix: str = "tourism-data",
) -> bytes | None:
    """Read one fixed dataset from local disk or an authenticated private Blob."""
    if data_source == "local":
        path = data_dir / filename
        if not path.is_file():
            return None
        try:
            return path.read_bytes()
        except OSError as exc:
            raise DataStorageError(f"Unable to read local dataset {filename}.") from exc

    if data_source != "blob":
        raise DataStorageError(f"Unsupported data source: {data_source!r}.")

    try:
        from vercel.blob import sync as blob
    except ImportError as exc:
        raise DataStorageError(
            "The vercel-blob Python SDK is not installed in this backend deployment."
        ) from exc

    pathname = _blob_path(blob_prefix, filename)
    try:
        result = blob.get_blob(pathname, access="private")
    except FileNotFoundError:
        # Vercel Blob's BlobNotFoundError is also a FileNotFoundError.
        return None
    except Exception as exc:  # SDK/auth/network failures must not look like missing files.
        raise DataStorageError(
            f"Private Blob read failed for configured dataset {filename}."
        ) from exc

    body = result.body
    if not isinstance(body, (bytes, bytearray)) or not body:
        raise DataStorageError(f"Private Blob dataset {filename} is empty or invalid.")
    return bytes(body)
