"""Deterministic filtering helpers for the historical hotel directory."""
from __future__ import annotations

from typing import Iterable
import pandas as pd


def filter_hotel_listings(
    hotels: pd.DataFrame,
    *,
    state: str = "Any state",
    city: str = "Any city",
    sources: Iterable[str] | None = None,
    search: str = "",
    use_price: bool = False,
    max_price: float = 10000,
    min_rating: float = 0.0,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Filter listings and return diagnostics for friendly empty-state messages.

    Missing prices/ratings are never fabricated. When a price filter is enabled,
    listings without a source price are excluded and counted in diagnostics.
    """
    if hotels is None or hotels.empty:
        return pd.DataFrame(columns=getattr(hotels, "columns", [])), {
            "before_price_filter": 0,
            "priced_before_price_filter": 0,
            "unpriced_before_price_filter": 0,
            "above_max_price": 0,
            "before_rating_filter": 0,
        }

    filtered = hotels.copy()
    if state and state != "Any state" and "State" in filtered.columns:
        filtered = filtered[filtered["State"].fillna("").astype(str).str.casefold() == str(state).casefold()]
    if city and city != "Any city" and "City" in filtered.columns:
        filtered = filtered[filtered["City"].fillna("").astype(str).str.casefold() == str(city).casefold()]

    selected_sources = list(sources or [])
    if selected_sources and "Source_Platform" in filtered.columns:
        selected = {str(value).casefold() for value in selected_sources}
        filtered = filtered[filtered["Source_Platform"].fillna("").astype(str).str.casefold().isin(selected)]
    elif sources is not None and len(selected_sources) == 0:
        filtered = filtered.iloc[0:0]

    query = str(search or "").strip().casefold()
    if query:
        search_columns = ["Hotel_Name", "City", "State", "Locality", "Address", "Landmark"]
        mask = pd.Series(False, index=filtered.index)
        for column in search_columns:
            if column in filtered.columns:
                mask |= filtered[column].fillna("").astype(str).str.casefold().str.contains(query, regex=False)
        filtered = filtered[mask]

    before_price_count = int(len(filtered))
    prices = pd.to_numeric(filtered.get("Price_Per_Night_INR", pd.Series(index=filtered.index, dtype=float)), errors="coerce")
    priced_count = int(prices.notna().sum())
    unpriced_count = int(prices.isna().sum())
    above_max_count = int((prices.notna() & prices.gt(float(max_price))).sum())

    if use_price:
        filtered = filtered[prices.notna() & prices.le(float(max_price))]

    before_rating_count = int(len(filtered))
    if float(min_rating) > 0 and "Rating_5_Scale" in filtered.columns:
        ratings = pd.to_numeric(filtered["Rating_5_Scale"], errors="coerce")
        filtered = filtered[ratings.notna() & ratings.ge(float(min_rating))]

    diagnostics = {
        "before_price_filter": before_price_count,
        "priced_before_price_filter": priced_count,
        "unpriced_before_price_filter": unpriced_count,
        "above_max_price": above_max_count,
        "before_rating_filter": before_rating_count,
    }
    return filtered, diagnostics
