"""Copy the approved root src/ helpers into backend/tourism_core/.

The original Streamlit app remains the source of truth for shared ML and data
helpers. Run this script whenever one of the listed root modules changes.
"""
from __future__ import annotations

from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src"
DESTINATION = ROOT / "backend" / "tourism_core"
MODULES = (
    "recommender.py",
    "hotel_filters.py",
    "hotel_utils.py",
    "destination_guide.py",
    "trip_planner.py",
    "curated_photos.py",
    "destination_catalog.py",
    "live_data.py",
    "photo_cache.py",
)


def main() -> None:
    DESTINATION.mkdir(parents=True, exist_ok=True)
    for filename in MODULES:
        source = SOURCE / filename
        if not source.is_file():
            raise FileNotFoundError(f"Shared source module not found: {source}")
        target = DESTINATION / filename
        shutil.copy2(source, target)
        # The Streamlit source imports via the top-level `src` package. Once
        # copied into the standalone API package, switch those two imports to
        # package-relative references so the API can run from Vercel's backend root.
        text = target.read_text(encoding="utf-8")
        text = text.replace("from src.curated_photos import", "from .curated_photos import")
        text = text.replace("from src.live_data import", "from .live_data import")
        target.write_text(text, encoding="utf-8")
    init = DESTINATION / "__init__.py"
    if not init.exists():
        init.write_text(
            '"""Synchronized copy of the repository src/ core for the API runtime."""\n',
            encoding="utf-8",
        )
    print(f"Synchronized {len(MODULES)} modules into {DESTINATION}")


if __name__ == "__main__":
    main()
