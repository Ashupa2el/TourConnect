from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
MODULES = (
    "recommender.py", "hotel_filters.py", "hotel_utils.py", "destination_guide.py",
    "trip_planner.py", "curated_photos.py", "destination_catalog.py", "live_data.py", "photo_cache.py",
)


class CoreSyncTests(unittest.TestCase):
    def test_backend_core_matches_streamlit_source(self):
        for filename in MODULES:
            with self.subTest(filename=filename):
                source = (ROOT / "src" / filename).read_text(encoding="utf-8")
                expected = source.replace("from src.curated_photos import", "from .curated_photos import")
                expected = expected.replace("from src.live_data import", "from .live_data import")
                backend_copy = (ROOT / "backend" / "tourism_core" / filename).read_text(encoding="utf-8")
                self.assertEqual(expected, backend_copy)


if __name__ == "__main__":
    unittest.main()
