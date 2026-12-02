"""Local dataset and core-logic smoke check for India Tourism Explorer.

Run from the project root:
    .venv\\Scripts\\python.exe scripts\\smoke_check.py

This does not start Streamlit or contact external APIs. It checks that the
local datasets are present, their required columns exist, core filters run,
and the recommender can produce a draft itinerary.
"""
from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.hotel_filters import filter_hotel_listings
from src.recommender import AttractionRecommender
from src.trip_planner import build_daywise_itinerary

DATA = ROOT / "data"
REQUIRED = {
    "attractions_clean.csv": {
        "attraction_id", "attraction_name", "city", "state", "attraction_type", "significance",
    },
    "hotels_master_cleaned.csv": {
        "Hotel_ID", "Hotel_Name", "City", "State", "Source_Platform", "Rating_5_Scale",
    },
    "travel_services_clean.csv": {
        "service_id", "provider_name", "service_type", "city", "state",
    },
}


def main() -> int:
    frames: dict[str, pd.DataFrame] = {}
    errors: list[str] = []

    for filename, required_columns in REQUIRED.items():
        path = DATA / filename
        if not path.is_file():
            errors.append(f"Missing dataset: {path}")
            continue
        try:
            frame = pd.read_csv(path, low_memory=False)
        except Exception as exc:  # pragma: no cover - depends on local file damage
            errors.append(f"Could not read {filename}: {exc}")
            continue
        missing = required_columns - set(frame.columns)
        if missing:
            errors.append(f"{filename} is missing columns: {', '.join(sorted(missing))}")
        if frame.empty:
            errors.append(f"{filename} contains no records")
        frames[filename] = frame

    if errors:
        print("DATASET CHECK: FAILED")
        for error in errors:
            print(f" - {error}")
        return 1

    attractions = frames["attractions_clean.csv"]
    hotels = frames["hotels_master_cleaned.csv"]
    providers = frames["travel_services_clean.csv"]

    try:
        recommender = AttractionRecommender(attractions)
        recommendations = recommender.recommend(
            interests=["Historical", "Culture"], preferred_time="Any time",
            state="Any state", city="Any city", max_budget=None, top_n=6,
        )
        if recommendations.empty:
            raise RuntimeError("The recommendation engine returned no rows for the smoke-test query.")
        itinerary = build_daywise_itinerary(recommendations, number_of_days=2, attractions_per_day=3)
        if not itinerary:
            raise RuntimeError("The itinerary helper did not produce a draft from recommendations.")
        filtered_hotels, hotel_info = filter_hotel_listings(
            hotels, state="Any state", city="Any city",
            sources=sorted(hotels["Source_Platform"].dropna().astype(str).unique()),
        )
        if filtered_hotels.empty:
            raise RuntimeError("The hotel directory returned no rows for an unrestricted filter.")
    except Exception as exc:
        print(f"CORE LOGIC CHECK: FAILED - {exc}")
        return 1

    print("INDIA TOURISM EXPLORER · LOCAL SMOKE CHECK")
    print("=" * 48)
    print(f"Attractions     : {len(attractions):,} records")
    print(f"Hotel listings  : {len(hotels):,} records / {hotels['Source_Platform'].nunique()} sources")
    print(f"Travel providers: {len(providers):,} records")
    print(f"Recommendations : {len(recommendations)} ranked matches")
    print(f"Itinerary draft : {len(itinerary)} day(s), {sum(len(day['attractions']) for day in itinerary)} place(s)")
    print(f"Hotel filter    : {len(filtered_hotels):,} matching records")
    print(f"Hotel price data: {hotel_info['priced_before_price_filter']:,} records with a source price")
    print("=" * 48)
    print("RESULT: PASS — local datasets and core logic are ready.")
    print("Note: this check does not verify internet access, live weather, Commons images or browser rendering.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
