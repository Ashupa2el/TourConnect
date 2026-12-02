"""Small, testable helpers for destination detail pages."""
from __future__ import annotations

from typing import Any
import pandas as pd


def filter_destination_records(
    frame: pd.DataFrame,
    city: str,
    state: str,
    city_column: str,
    state_column: str,
) -> pd.DataFrame:
    """Return rows matching both city and state, case-insensitively.

    Missing city/state values never match. The original frame is not mutated.
    """
    if frame is None or frame.empty:
        return frame.iloc[0:0].copy() if isinstance(frame, pd.DataFrame) else pd.DataFrame()
    if city_column not in frame.columns or state_column not in frame.columns:
        return frame.iloc[0:0].copy()
    city_key = str(city or "").strip().casefold()
    state_key = str(state or "").strip().casefold()
    if not city_key or not state_key:
        return frame.iloc[0:0].copy()
    city_values = frame[city_column].fillna("").astype(str).str.strip().str.casefold()
    state_values = frame[state_column].fillna("").astype(str).str.strip().str.casefold()
    return frame.loc[city_values.eq(city_key) & state_values.eq(state_key)].copy()


def destination_metrics(attractions: pd.DataFrame) -> dict[str, Any]:
    """Summarize only values present in the supplied attraction records."""
    if attractions is None or attractions.empty:
        return {"attraction_count": 0, "average_rating": None, "categories": []}
    rating_col = "google_rating" if "google_rating" in attractions.columns else None
    average_rating = None
    if rating_col:
        ratings = pd.to_numeric(attractions[rating_col], errors="coerce").dropna()
        if not ratings.empty:
            average_rating = round(float(ratings.mean()), 1)
    type_col = "attraction_type" if "attraction_type" in attractions.columns else None
    categories = []
    if type_col:
        categories = sorted({str(v).strip() for v in attractions[type_col].dropna()
                             if str(v).strip() and str(v).strip().casefold() not in {"nan", "none"}})
    return {
        "attraction_count": int(len(attractions)),
        "average_rating": average_rating,
        "categories": categories,
    }
