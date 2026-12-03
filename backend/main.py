from __future__ import annotations

import os
import sys
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from threading import Lock
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from tourism_core.data_storage import DataStorageError, get_data_source, read_dataset_bytes
from tourism_core.curated_photos import curated_photo_candidates
from tourism_core.destination_catalog import (
    attraction_photo_query_variants,
    destination_profile,
)
from tourism_core.destination_guide import destination_metrics, filter_destination_records
from tourism_core.hotel_filters import filter_hotel_listings
from tourism_core.hotel_utils import prepare_hotel_display_types
from tourism_core.live_data import fetch_destination_weather, is_allowed_commons_image_url
from tourism_core.photo_cache import get_commons_photo_gallery
from tourism_core.recommender import AttractionRecommender
from tourism_core.trip_planner import build_daywise_itinerary

APP_VERSION = "0.2.0"
PROJECT_ROOT = BACKEND_DIR.parent
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DATA_DIR = Path(os.getenv("TOURISM_DATA_DIR", str(DEFAULT_DATA_DIR))).expanduser().resolve()
DATA_FILES = {
    "attractions": ("attractions_clean.csv", {
        "attraction_id", "attraction_name", "city", "state", "attraction_type", "significance"
    }),
    "hotels": ("hotels_master_cleaned.csv", {
        "Hotel_ID", "Hotel_Name", "City", "State", "Source_Platform", "Rating_5_Scale"
    }),
    "providers": ("travel_services_clean.csv", {
        "service_id", "provider_name", "service_type", "city", "state"
    }),
}


def _cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "http://localhost:3000")
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


app = FastAPI(
    title="India Tourism Explorer API",
    description=(
        "Read-only API for the India Tourism Explorer web client. Attraction ranking "
        "uses TF-IDF and cosine similarity; hotel and provider data are historical snapshots."
    ),
    version=APP_VERSION,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


class RecommendationRequest(BaseModel):
    interests: list[str] = Field(default_factory=list, max_length=12)
    attraction_types: list[str] = Field(default_factory=list, max_length=20)
    keywords: str = Field(default="", max_length=240)
    preferred_time: str = "Any time"
    state: str = "Any state"
    city: str = "Any city"
    max_budget: float | None = Field(default=None, ge=0, le=1_000_000)
    include_unknown_cost: bool = False
    top_n: int = Field(default=6, ge=1, le=20)


class ItineraryRequest(RecommendationRequest):
    number_of_days: int = Field(default=2, ge=1, le=14)
    attractions_per_day: int = Field(default=2, ge=1, le=5)


class DataUnavailableError(RuntimeError):
    def __init__(self, missing: list[str]):
        self.missing = missing
        super().__init__("Required tourism datasets are not configured.")


@lru_cache(maxsize=1)
def get_data_frames() -> dict[str, pd.DataFrame]:
    """Load approved local or private-Blob CSV snapshots once per process."""
    frames: dict[str, pd.DataFrame] = {}
    missing: list[str] = []
    data_source = get_data_source(DATA_DIR, [entry[0] for entry in DATA_FILES.values()])

    for logical_name, (filename, required_columns) in DATA_FILES.items():
        payload = read_dataset_bytes(
            filename=filename,
            data_dir=DATA_DIR,
            data_source=data_source,
            blob_prefix=os.getenv("TOURISM_BLOB_PREFIX", "tourism-data"),
        )
        if payload is None:
            missing.append(filename)
            continue

        frame = pd.read_csv(BytesIO(payload), low_memory=False)
        absent = required_columns - set(frame.columns)
        if absent:
            raise ValueError(f"{filename} is missing required columns: {sorted(absent)}")
        if frame.empty:
            raise ValueError(f"{filename} contains no records.")
        frames[logical_name] = frame

    if missing:
        raise DataUnavailableError(missing)
    frames["hotels"] = prepare_hotel_display_types(frames["hotels"])
    return frames


_recommender: AttractionRecommender | None = None
_recommender_lock = Lock()


def get_recommender() -> AttractionRecommender:
    global _recommender
    if _recommender is None:
        with _recommender_lock:
            if _recommender is None:
                _recommender = AttractionRecommender(get_data_frames()["attractions"])
    return _recommender


def _require_data() -> dict[str, pd.DataFrame]:
    try:
        return get_data_frames()
    except DataUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "tourism_data_not_configured",
                "message": "The API is running, but one or more approved tourism CSV files are unavailable.",
                "missing_files": exc.missing,
                "data_source": get_data_source(DATA_DIR, [entry[0] for entry in DATA_FILES.values()]),
                "next_step": "Upload the approved CSV files to the connected private Blob store, or configure TOURISM_DATA_DIR for local development.",
            },
        ) from exc
    except DataStorageError as exc:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "tourism_data_store_unavailable",
                "message": "The configured private tourism data store could not be accessed.",
                "data_source": get_data_source(DATA_DIR, [entry[0] for entry in DATA_FILES.values()]),
                "next_step": "Check the private Blob store connection and the backend project's Vercel storage credentials.",
            },
        ) from exc


def _json_value(value: Any) -> Any:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(value, "item"):
        try:
            return value.item()
        except (ValueError, AttributeError):
            pass
    if isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def _records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return [{key: _json_value(value) for key, value in row.items()} for row in frame.to_dict(orient="records")]


def _clean_options(series: pd.Series) -> list[str]:
    values = series.dropna().astype(str).str.strip()
    return sorted(value for value in values.unique().tolist() if value and value.casefold() not in {"nan", "none"})


def _recommend(payload: RecommendationRequest) -> pd.DataFrame:
    return get_recommender().recommend(
        interests=payload.interests,
        attraction_types=payload.attraction_types,
        keywords=payload.keywords,
        preferred_time=payload.preferred_time,
        state=payload.state,
        city=payload.city,
        max_budget=payload.max_budget,
        include_unknown_cost=payload.include_unknown_cost,
        top_n=payload.top_n,
    )


@app.get("/")
def root() -> dict[str, str]:
    return {"name": "India Tourism Explorer API", "version": APP_VERSION, "docs": "/docs", "health": "/health"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "india-tourism-explorer-api", "version": APP_VERSION}


@app.get("/api/v1/readiness")
def readiness() -> dict[str, Any]:
    data_source = get_data_source(DATA_DIR, [entry[0] for entry in DATA_FILES.values()])
    try:
        frames = get_data_frames()
    except DataUnavailableError as exc:
        return {
            "api_ready": True,
            "data_ready": False,
            "missing_files": exc.missing,
            "data_source": data_source,
            "data_directory_configured": data_source == "local",
            "note": "The API is healthy, but the complete tourism dataset set is not available.",
        }
    except DataStorageError:
        return {
            "api_ready": True,
            "data_ready": False,
            "missing_files": [],
            "data_source": data_source,
            "data_directory_configured": False,
            "storage_error": "private_data_store_unavailable",
            "note": "The private data store is configured but could not be accessed. Check Vercel Blob connection and credentials.",
        }

    return {
        "api_ready": True,
        "data_ready": True,
        "missing_files": [],
        "data_source": data_source,
        "data_directory_configured": data_source == "local",
        "records": {
            "attractions": int(len(frames["attractions"])),
            "hotels": int(len(frames["hotels"])),
            "providers": int(len(frames["providers"])),
        },
        "note": "All required tourism datasets loaded successfully.",
    }


@app.get("/api/v1/overview")
def overview() -> dict[str, Any]:
    frames = _require_data()
    attractions, hotels, providers = frames["attractions"], frames["hotels"], frames["providers"]
    prices = pd.to_numeric(hotels.get("Price_Per_Night_INR", pd.Series(dtype=float)), errors="coerce")
    return {
        "attractions": int(len(attractions)),
        "hotels": int(len(hotels)),
        "providers": int(len(providers)),
        "hotel_sources": _clean_options(hotels["Source_Platform"]),
        "hotels_with_source_price": int(prices.notna().sum()),
        "data_mode": "historical snapshots",
        "live_booking": False,
    }


@app.get("/api/v1/catalog")
def catalog() -> dict[str, Any]:
    frames = _require_data()
    attractions = frames["attractions"]
    hotels, providers = frames["hotels"], frames["providers"]
    hotel_locations = (
        hotels[["State", "City"]].dropna().drop_duplicates().sort_values(["State", "City"])
        .rename(columns={"State": "state", "City": "city"}).to_dict(orient="records")
    )
    provider_locations = (
        providers[["state", "city"]].dropna().drop_duplicates().sort_values(["state", "city"])
        .to_dict(orient="records")
    )
    return {
        "states": _clean_options(attractions["state"]),
        "cities": _clean_options(attractions["city"]),
        "interests": _clean_options(attractions["significance"]),
        "attraction_types": _clean_options(attractions["attraction_type"]),
        "hotel_states": _clean_options(hotels["State"]),
        "hotel_sources": _clean_options(hotels["Source_Platform"]),
        "hotel_locations": hotel_locations,
        "provider_states": _clean_options(providers["state"]),
        "provider_types": _clean_options(providers["service_type"]),
        "provider_locations": provider_locations,
        "visit_times": ["Any time", "Morning", "Afternoon", "Evening"],
    }


@app.get("/api/v1/destinations")
def destinations(
    state: str | None = None,
    q: str | None = Query(default=None, max_length=100),
) -> dict[str, Any]:
    attractions = _require_data()["attractions"].copy()
    if state:
        attractions = attractions[attractions["state"].fillna("").astype(str).str.casefold() == state.casefold()]
    if q:
        needle = q.strip().casefold()
        mask = attractions["city"].fillna("").astype(str).str.casefold().str.contains(needle, regex=False)
        mask |= attractions["state"].fillna("").astype(str).str.casefold().str.contains(needle, regex=False)
        mask |= attractions["attraction_name"].fillna("").astype(str).str.casefold().str.contains(needle, regex=False)
        attractions = attractions[mask]
    grouped = []
    for (city, state_name), group in attractions.groupby(["city", "state"], dropna=False):
        city_text, state_text = str(city or ""), str(state_name or "")
        if not city_text or city_text.casefold() in {"nan", "none"}:
            continue
        metrics = destination_metrics(group)
        grouped.append({
            "city": city_text,
            "state": state_text,
            "attraction_count": metrics["attraction_count"],
            "average_rating": metrics["average_rating"],
            "categories": metrics["categories"],
        })
    grouped.sort(key=lambda item: (item["state"], item["city"]))
    return {"total": len(grouped), "items": grouped[:250]}


@app.get("/api/v1/destinations/{state}/{city}")
def destination_detail(state: str, city: str) -> dict[str, Any]:
    frames = _require_data()
    attraction_rows = filter_destination_records(frames["attractions"], city, state, "city", "state")
    hotel_rows = filter_destination_records(frames["hotels"], city, state, "City", "State")
    provider_rows = filter_destination_records(frames["providers"], city, state, "city", "state")
    if attraction_rows.empty:
        raise HTTPException(status_code=404, detail="No attraction records match this city and state in the supplied catalogue.")
    return {
        "city": city,
        "state": state,
        "profile": destination_profile(city, state),
        "metrics": destination_metrics(attraction_rows),
        "attractions": _records(attraction_rows.head(60)),
        "hotel_count": int(len(hotel_rows)),
        "provider_count": int(len(provider_rows)),
        "data_note": "Counts describe the supplied historical project snapshots, not live inventory.",
    }


@app.post("/api/v1/recommendations")
def recommendations(payload: RecommendationRequest) -> dict[str, Any]:
    try:
        result = _recommend(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "method": "TF-IDF + cosine similarity",
        "score_note": "Similarity is a text-relevance score, not a probability, classifier confidence or accuracy.",
        "total": int(len(result)),
        "items": _records(result),
    }


@app.post("/api/v1/itinerary")
def itinerary(payload: ItineraryRequest) -> dict[str, Any]:
    try:
        ranked = _recommend(payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    draft = build_daywise_itinerary(ranked, payload.number_of_days, payload.attractions_per_day)
    return {
        "days": draft,
        "attraction_count": sum(len(day["attractions"]) for day in draft),
        "note": "This is a draft distribution of ranked places. It does not calculate routes, distances, opening hours or travel times.",
    }


@app.get("/api/v1/hotels")
def hotels(
    state: str = "Any state",
    city: str = "Any city",
    sources: list[str] | None = Query(default=None),
    search: str = Query(default="", max_length=160),
    use_price: bool = False,
    max_price: float = Query(default=10000, ge=0, le=1_000_000),
    min_rating: float = Query(default=0, ge=0, le=5),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
) -> dict[str, Any]:
    frame = _require_data()["hotels"]
    selected_sources: list[str] | None
    if sources is None:
        selected_sources = None  # No query parameter means use every source.
    elif sources == ["__none__"]:
        selected_sources = []  # Explicit empty selection means no source is selected.
    else:
        selected_sources = sources
    filtered, diagnostics = filter_hotel_listings(
        frame, state=state, city=city, sources=selected_sources,
        search=search, use_price=use_price, max_price=max_price, min_rating=min_rating,
    )
    total = len(filtered)
    start = (page - 1) * page_size
    return {"total": total, "page": page, "page_size": page_size, "diagnostics": diagnostics, "items": _records(filtered.iloc[start:start + page_size])}


@app.get("/api/v1/providers")
def providers(
    state: str = "Any state",
    city: str = "Any city",
    service_type: str = "All categories",
    q: str = Query(default="", max_length=160),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
) -> dict[str, Any]:
    frame = _require_data()["providers"].copy()
    if state != "Any state":
        frame = frame[frame["state"].fillna("").astype(str).str.casefold() == state.casefold()]
    if city != "Any city":
        frame = frame[frame["city"].fillna("").astype(str).str.casefold() == city.casefold()]
    if service_type != "All categories":
        frame = frame[frame["service_type"].fillna("").astype(str).str.casefold() == service_type.casefold()]
    if q.strip():
        needle = q.strip().casefold()
        mask = frame["provider_name"].fillna("").astype(str).str.casefold().str.contains(needle, regex=False)
        if "address" in frame.columns:
            mask |= frame["address"].fillna("").astype(str).str.casefold().str.contains(needle, regex=False)
        frame = frame[mask]
    total = len(frame)
    start = (page - 1) * page_size
    return {"total": total, "page": page, "page_size": page_size, "items": _records(frame.iloc[start:start + page_size])}


@app.get("/api/v1/photos/curated")
def curated_photos(query: str = Query(min_length=2, max_length=120)) -> dict[str, Any]:
    photos = [photo for photo in curated_photo_candidates(query) if is_allowed_commons_image_url(photo.get("image_url", ""))]
    return {"query": query, "total": len(photos), "items": photos}


@app.get("/api/v1/photos/gallery")
def photo_gallery(
    attraction_name: str = Query(min_length=2, max_length=120),
    city: str = Query(default="", max_length=100),
    state: str = Query(default="", max_length=100),
) -> dict[str, Any]:
    queries = attraction_photo_query_variants(attraction_name, city, state)
    gallery: list[dict[str, str]] = []
    matched_query = ""
    for term in queries[:2]:
        try:
            found = get_commons_photo_gallery(term, max_photos=3, timeout=5)
        except Exception:
            found = []
        if found:
            gallery, matched_query = found, term
            break
    safe_gallery = [photo for photo in gallery if is_allowed_commons_image_url(photo.get("image_url", ""))]
    return {"query": matched_query or attraction_name, "total": len(safe_gallery), "items": safe_gallery}


@app.get("/api/v1/weather")
def weather(city: str = Query(min_length=2, max_length=100), state: str = Query(default="", max_length=100)) -> dict[str, Any]:
    try:
        return fetch_destination_weather(city, state, timeout=8)
    except (LookupError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Weather service is temporarily unavailable: {exc}") from exc
