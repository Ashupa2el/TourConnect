"""Process-local, bounded cache for reusable Wikimedia Commons photos.

Successful image metadata and image bytes are cached in an LRU. Negative
lookups receive only a short cooldown, so a transient network/API problem does
not hide destination photographs for an entire day.
"""
from __future__ import annotations

from collections import OrderedDict
from threading import RLock
from time import monotonic, time
from typing import Any
from pathlib import Path
import hashlib
import json
import os

from src.live_data import find_commons_photo_candidates, fetch_commons_image, is_allowed_commons_image_url

_MISS_TTL_SECONDS = 120.0
_IMAGE_MISS_TTL_SECONDS = 90.0
_MAX_PHOTO_ENTRIES = 256
_MAX_IMAGE_ENTRIES = 128
_MAX_GALLERY_ENTRIES = 72
_SUCCESS_TTL_SECONDS = 86_400.0
_DISK_TTL_SECONDS = 30 * 86_400.0


def _cache_root() -> Path:
    """Use the user's OS cache directory, not the project/repository folder."""
    override = os.environ.get("ITE_PHOTO_CACHE_DIR", "").strip()
    if override:
        root = Path(override).expanduser()
    elif os.environ.get("LOCALAPPDATA"):
        # v3 stores metadata only alongside image bytes that passed host,
        # content-type and file-signature validation.
        root = Path(os.environ["LOCALAPPDATA"]) / "IndiaTourismExplorer" / "commons_v3"
    else:
        root = Path.home() / ".cache" / "IndiaTourismExplorer" / "commons_v3"
    try:
        root.mkdir(parents=True, exist_ok=True)
    except OSError:
        return None
    return root


def _disk_key(prefix: str, value: str, suffix: str) -> Path | None:
    root = _cache_root()
    if root is None:
        return None
    digest = hashlib.sha256(str(value).encode("utf-8")).hexdigest()
    return root / f"{prefix}_{digest}.{suffix}"


def _read_disk_json(prefix: str, key: str) -> dict[str, str] | None:
    try:
        path = _disk_key(prefix, key, "json")
        if path is None:
            return None
        payload = json.loads(path.read_text(encoding="utf-8"))
        if time() - float(payload.get("saved_at", 0)) > _DISK_TTL_SECONDS:
            path.unlink(missing_ok=True)
            return None
        data = payload.get("data")
        return data if isinstance(data, dict) else None
    except (OSError, ValueError, TypeError):
        return None


def _write_disk_json(prefix: str, key: str, data: dict[str, str]) -> None:
    try:
        path = _disk_key(prefix, key, "json")
        if path is None:
            return
        path.write_text(json.dumps({"saved_at": time(), "data": data}, ensure_ascii=False), encoding="utf-8")
    except OSError:
        # Persistent caching is an optimisation; the in-memory cache still works.
        return


def _read_disk_image(key: str) -> bytes | None:
    try:
        path = _disk_key("image", key, "bin")
        meta_path = _disk_key("image", key, "json")
        if path is None or meta_path is None:
            return None
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if time() - float(meta.get("saved_at", 0)) > _DISK_TTL_SECONDS:
            path.unlink(missing_ok=True)
            meta_path.unlink(missing_ok=True)
            return None
        data = path.read_bytes()
        if not data or len(data) > 12_000_000:
            return None
        if data[:3] == b"\xff\xd8\xff" or data.startswith(b"\x89PNG\r\n\x1a\n") or (data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
            return data
    except (OSError, ValueError, TypeError):
        return None
    return None


def _write_disk_image(key: str, data: bytes) -> None:
    try:
        image_path = _disk_key("image", key, "bin")
        meta_path = _disk_key("image", key, "json")
        if image_path is None or meta_path is None:
            return
        image_path.write_bytes(data)
        meta_path.write_text(json.dumps({"saved_at": time()}), encoding="utf-8")
        # Keep the on-disk image cache bounded (roughly 120 most-recent photos).
        root = image_path.parent
        images = sorted(root.glob("image_*.bin"), key=lambda item: item.stat().st_mtime, reverse=True)
        for stale in images[120:]:
            stale.unlink(missing_ok=True)
            stale.with_suffix(".json").unlink(missing_ok=True)
    except OSError:
        return

_lock = RLock()
_photo_success: OrderedDict[str, dict[str, str]] = OrderedDict()
_image_success: OrderedDict[str, bytes] = OrderedDict()
_photo_misses: dict[str, float] = {}
_gallery_success: OrderedDict[str, list[dict[str, str]]] = OrderedDict()
_gallery_misses: dict[str, float] = {}
_image_misses: dict[str, float] = {}


def _remember_success(cache: OrderedDict, key: str, value: Any, max_entries: int) -> Any:
    cache[key] = (monotonic() + _SUCCESS_TTL_SECONDS, value)
    cache.move_to_end(key)
    while len(cache) > max_entries:
        cache.popitem(last=False)
    return value


def _miss_is_active(misses: dict[str, float], key: str, now: float) -> bool:
    expires_at = misses.get(key)
    if expires_at is None:
        return False
    if expires_at <= now:
        misses.pop(key, None)
        return False
    return True


def _remember_image(image_url: str, image_bytes: bytes) -> None:
    """Remember verified bytes in both the in-memory and persistent caches."""
    _remember_success(_image_success, image_url, image_bytes, _MAX_IMAGE_ENTRIES)
    _write_disk_image(image_url, image_bytes)


def get_commons_photo(query: str, timeout: int = 7) -> dict[str, str] | None:
    """Return a photo only after at least one licensed image download validates.

    Wikimedia search results can include thumbnails that are subsequently
    unavailable (deleted files, temporary CDN errors, redirects or HTML error
    pages). We try a few title-matched candidates and only cache metadata after
    the corresponding image bytes have passed host and file-signature checks.
    """
    key = str(query or "").strip()
    if not key:
        return None
    now = monotonic()
    with _lock:
        if key in _photo_success:
            expires_at, cached_photo = _photo_success[key]
            if expires_at > now:
                _photo_success.move_to_end(key)
                return dict(cached_photo)
            _photo_success.pop(key, None)
        if _miss_is_active(_photo_misses, key, now):
            return None

    # A persistent metadata entry is trusted only when its exact image bytes
    # are also present and validate in the local cache.
    disk_photo = _read_disk_json("photo", key)
    if disk_photo and disk_photo.get("image_url") and disk_photo.get("source_url"):
        image_url = str(disk_photo["image_url"])
        disk_image = _read_disk_image(image_url)
        if disk_image:
            with _lock:
                _remember_image(image_url, disk_image)
                _remember_success(_photo_success, key, dict(disk_photo), _MAX_PHOTO_ENTRIES)
            return dict(disk_photo)

    candidates = find_commons_photo_candidates(key, timeout=timeout, max_candidates=4)
    tried_urls: set[str] = set()

    def try_candidates(items: list[dict[str, str]]) -> dict[str, str] | None:
        for photo in items:
            image_url = str(photo.get("image_url") or "")
            if not image_url or image_url in tried_urls or not is_allowed_commons_image_url(image_url):
                continue
            tried_urls.add(image_url)
            image_bytes = fetch_commons_image(image_url, timeout=max(timeout, 7))
            if not image_bytes:
                continue
            with _lock:
                _photo_misses.pop(key, None)
                _remember_image(image_url, image_bytes)
                _remember_success(_photo_success, key, dict(photo), _MAX_PHOTO_ENTRIES)
                _write_disk_json("photo", key, dict(photo))
            return dict(photo)
        return None

    selected = try_candidates(candidates)
    if selected:
        return selected

    # A curated manifest should avoid a metadata search on the happy path. If a
    # particular thumbnail has moved or is unavailable, try Commons dynamically
    # rather than immediately falling back to an illustration.
    if any(str(item.get("curated", "")).casefold() == "true" for item in candidates):
        try:
            dynamic_candidates = find_commons_photo_candidates(
                key, timeout=timeout, max_candidates=4, skip_curated=True
            )
            selected = try_candidates(dynamic_candidates)
            if selected:
                return selected
        except Exception:
            pass

    with _lock:
        _photo_misses[key] = monotonic() + _MISS_TTL_SECONDS
    return None


def get_commons_photo_gallery(
    query: str, max_photos: int = 3, timeout: int = 7,
) -> list[dict[str, str]]:
    """Return up to three distinct, reusable and byte-validated photos for a landmark.

    Exact curated imagery is kept first, with additional strict-title Commons
    matches following it. Both the metadata list and verified image bytes are
    cached outside the project directory. Missing galleries get only a short
    cooldown so a temporary network failure can recover on the next visit.
    """
    query = str(query or "").strip()
    if not query:
        return []
    max_photos = max(1, min(int(max_photos), 3))
    key = f"{query.casefold()}|gallery|{max_photos}"
    now = monotonic()

    cached_photos: list[dict[str, str]] | None = None
    with _lock:
        cached = _gallery_success.get(key)
        if cached:
            expires_at, photos = cached
            if expires_at > now:
                _gallery_success.move_to_end(key)
                cached_photos = [dict(photo) for photo in photos]
            else:
                _gallery_success.pop(key, None)
        if cached_photos is None and _miss_is_active(_gallery_misses, key, now):
            return []

    # Validate image bytes outside the global cache lock. A missing CDN object
    # may require a network retry; it must not block unrelated photo requests.
    if cached_photos is not None:
        valid_cached = []
        for photo in cached_photos:
            image_url = str(photo.get("image_url", ""))
            if image_url and get_commons_image(image_url, timeout=timeout):
                valid_cached.append(photo)
        if len(valid_cached) == len(cached_photos):
            return valid_cached
        with _lock:
            _gallery_success.pop(key, None)

    # Persisted gallery metadata can be reused only when every referenced
    # image has corresponding validated bytes in the OS cache.
    disk_gallery = _read_disk_json("gallery", key)
    persisted_seed: list[dict[str, str]] = []
    if disk_gallery and disk_gallery.get("photos_json"):
        try:
            saved_photos = json.loads(disk_gallery["photos_json"])
        except (TypeError, ValueError):
            saved_photos = []
        for photo in saved_photos if isinstance(saved_photos, list) else []:
            if not isinstance(photo, dict):
                continue
            image_url = str(photo.get("image_url", ""))
            image_bytes = _read_disk_image(image_url) if image_url else None
            if image_bytes and is_allowed_commons_image_url(image_url):
                persisted_seed.append(dict(photo))
            if len(persisted_seed) >= max_photos:
                break
        if persisted_seed:
            with _lock:
                _remember_success(_gallery_success, key, persisted_seed, _MAX_GALLERY_ENTRIES)
            if len(persisted_seed) >= max_photos:
                return persisted_seed[:max_photos]

    candidates = find_commons_photo_candidates(
        query, timeout=timeout, max_candidates=max_photos * 3, include_alternates=True
    )
    selected: list[dict[str, str]] = list(persisted_seed)
    seen_urls: set[str] = {str(photo.get("image_url", "")) for photo in persisted_seed}
    for candidate in candidates:
        image_url = str(candidate.get("image_url") or "").strip()
        if not image_url or image_url in seen_urls or not is_allowed_commons_image_url(image_url):
            continue
        seen_urls.add(image_url)
        image_bytes = fetch_commons_image(image_url, timeout=max(timeout, 7))
        if not image_bytes:
            continue
        photo = dict(candidate)
        selected.append(photo)
        with _lock:
            _remember_image(image_url, image_bytes)
            _photo_misses.pop(query, None)
        if len(selected) >= max_photos:
            break

    with _lock:
        if selected:
            _gallery_misses.pop(key, None)
            _remember_success(_gallery_success, key, selected, _MAX_GALLERY_ENTRIES)
            _write_disk_json("gallery", key, {"photos_json": json.dumps(selected, ensure_ascii=False)})
        else:
            _gallery_misses[key] = monotonic() + _MISS_TTL_SECONDS
    return [dict(photo) for photo in selected]


def get_commons_image(image_url: str, timeout: int = 9) -> bytes | None:
    """Return validated cached bytes; retry failed downloads after two minutes."""
    key = str(image_url or "").strip()
    if not key:
        return None
    now = monotonic()
    with _lock:
        if key in _image_success:
            expires_at, cached_image = _image_success[key]
            if expires_at > now:
                _image_success.move_to_end(key)
                return cached_image
            _image_success.pop(key, None)
        if _miss_is_active(_image_misses, key, now):
            return None

    disk_image = _read_disk_image(key)
    if disk_image:
        with _lock:
            _remember_success(_image_success, key, disk_image, _MAX_IMAGE_ENTRIES)
        return disk_image

    image_bytes = fetch_commons_image(key, timeout=timeout)
    with _lock:
        if image_bytes:
            _image_misses.pop(key, None)
            _remember_success(_image_success, key, image_bytes, _MAX_IMAGE_ENTRIES)
            _write_disk_image(key, image_bytes)
            return image_bytes
        _image_misses[key] = monotonic() + _IMAGE_MISS_TTL_SECONDS
    return None


def clear_photo_cache(query: str | None = None) -> None:
    """Clear photo lookup state (useful for an explicit user refresh)."""
    with _lock:
        if query is None:
            _photo_success.clear()
            _photo_misses.clear()
            _gallery_success.clear()
            _gallery_misses.clear()
            return
        key = str(query).strip()
        _photo_success.pop(key, None)
        _photo_misses.pop(key, None)
        for gallery_key in list(_gallery_success):
            if gallery_key.startswith(key.casefold() + "|gallery|"):
                _gallery_success.pop(gallery_key, None)
        for gallery_key in list(_gallery_misses):
            if gallery_key.startswith(key.casefold() + "|gallery|"):
                _gallery_misses.pop(gallery_key, None)


def clear_image_cache(image_url: str | None = None) -> None:
    """Clear image-byte lookup state (useful for an explicit user refresh)."""
    with _lock:
        if image_url is None:
            _image_success.clear()
            _image_misses.clear()
            return
        key = str(image_url).strip()
        _image_success.pop(key, None)
        _image_misses.pop(key, None)


def clear_all_photo_caches() -> None:
    clear_photo_cache()
    clear_image_cache()


def cache_stats() -> dict[str, int]:
    """Expose small cache counts for diagnostics and unit tests."""
    with _lock:
        return {
            "photo_success": len(_photo_success), "photo_misses": len(_photo_misses),
            "gallery_success": len(_gallery_success), "gallery_misses": len(_gallery_misses),
            "image_success": len(_image_success), "image_misses": len(_image_misses),
        }
