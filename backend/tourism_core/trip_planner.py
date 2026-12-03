"""Small, transparent itinerary helpers for the India Tourism Explorer."""
from __future__ import annotations

from typing import Any
import pandas as pd


def _clean_scalar(value: Any) -> Any:
    """Convert pandas/numpy missing values into JSON-friendly Python values."""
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
    return value


def build_daywise_itinerary(
    recommendations: pd.DataFrame,
    number_of_days: int,
    attractions_per_day: int = 2,
) -> list[dict[str, Any]]:
    """Split ranked attraction recommendations into a simple day-wise draft.

    The helper does not estimate distances, travel durations, opening hours, or
    route order. It distributes the already-ranked recommendations evenly and
    labels the result as a planning draft for the user to review.
    """
    days = max(1, min(int(number_of_days), 14))
    per_day = max(1, min(int(attractions_per_day), 5))
    if recommendations is None or recommendations.empty:
        return []

    rows = recommendations.head(days * per_day).to_dict(orient="records")
    itinerary: list[dict[str, Any]] = [
        {"day": day, "attractions": []} for day in range(1, days + 1)
    ]
    for index, row in enumerate(rows):
        day_index = min(index // per_day, days - 1)
        cleaned = {key: _clean_scalar(value) for key, value in row.items()}
        itinerary[day_index]["attractions"].append(cleaned)
    return [entry for entry in itinerary if entry["attractions"]]
