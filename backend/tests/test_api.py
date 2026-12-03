from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

import main


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)
        self.frames = {
            "attractions": pd.DataFrame([
                {"attraction_id": "1", "attraction_name": "Taj Mahal", "city": "Agra", "state": "Uttar Pradesh", "attraction_type": "Monument", "significance": "Historical", "best_time_to_visit": "Morning", "entrance_fee_inr": 50, "google_rating": 4.8, "visit_duration_hours": 2},
                {"attraction_id": "2", "attraction_name": "Agra Fort", "city": "Agra", "state": "Uttar Pradesh", "attraction_type": "Fort", "significance": "Historical", "best_time_to_visit": "All", "entrance_fee_inr": 40, "google_rating": 4.6, "visit_duration_hours": 1.5},
            ]),
            "hotels": pd.DataFrame([
                {"Hotel_ID": "h1", "Hotel_Name": "Test Hotel", "City": "Agra", "State": "Uttar Pradesh", "Source_Platform": "MakeMyTrip", "Rating_5_Scale": 4.2, "Price_Per_Night_INR": 2500, "Property_Type": "Hotel"},
            ]),
            "providers": pd.DataFrame([
                {"service_id": "s1", "provider_name": "Agra Tours", "service_type": "Tour Operator", "city": "Agra", "state": "Uttar Pradesh", "address": "Agra"},
            ]),
        }
        self.frames["hotels"] = main.prepare_hotel_display_types(self.frames["hotels"])
        self.data_patch = patch.object(main, "get_data_frames", return_value=self.frames)
        self.data_patch.start()
        main._recommender = None

    def tearDown(self):
        self.data_patch.stop()
        main._recommender = None

    def test_health_does_not_require_datasets(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_overview_uses_supplied_frames(self):
        response = self.client.get("/api/v1/overview")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["attractions"], 2)
        self.assertEqual(response.json()["hotels_with_source_price"], 1)

    def test_catalog_returns_filter_options(self):
        response = self.client.get("/api/v1/catalog")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["states"], ["Uttar Pradesh"])

    def test_recommendation_uses_existing_tfidf_engine(self):
        response = self.client.post("/api/v1/recommendations", json={"interests": ["Historical"], "top_n": 2})
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["method"], "TF-IDF + cosine similarity")
        self.assertEqual(body["total"], 2)
        self.assertIn("similarity_score", body["items"][0])

    def test_recommendation_requires_preference(self):
        response = self.client.post("/api/v1/recommendations", json={"interests": [], "keywords": ""})
        self.assertEqual(response.status_code, 422)

    def test_hotel_filters_preserve_snapshot_fields(self):
        response = self.client.get("/api/v1/hotels", params={"city": "Agra", "use_price": "true", "max_price": 3000})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total"], 1)
        self.assertEqual(response.json()["items"][0]["Price_Per_Night_INR"], 2500)


    def test_empty_hotel_source_selection_returns_no_rows(self):
        response = self.client.get("/api/v1/hotels", params={"sources": "__none__"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["total"], 0)

    def test_provider_filter(self):
        response = self.client.get("/api/v1/providers", params={"city": "Agra", "q": "Tours"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["items"][0]["provider_name"], "Agra Tours")

    def test_itinerary_is_explicitly_a_draft(self):
        response = self.client.post("/api/v1/itinerary", json={"interests": ["Historical"], "number_of_days": 2, "attractions_per_day": 1})
        self.assertEqual(response.status_code, 200)
        self.assertIn("does not calculate routes", response.json()["note"])

    def test_missing_dataset_is_a_clear_503(self):
        missing = main.DataUnavailableError(["attractions_clean.csv"])
        with patch.object(main, "get_data_frames", side_effect=missing):
            response = self.client.get("/api/v1/overview")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "tourism_data_not_configured")

    def test_readiness_reports_loaded_dataset_counts(self):
        response = self.client.get("/api/v1/readiness")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["api_ready"])
        self.assertTrue(body["data_ready"])
        self.assertEqual(body["records"], {"attractions": 2, "hotels": 1, "providers": 1})

    def test_curated_photo_endpoint_is_independent_of_csv_data(self):
        response = self.client.get("/api/v1/photos/curated", params={"query": "Taj Mahal"})
        self.assertEqual(response.status_code, 200)
        self.assertGreaterEqual(response.json()["total"], 1)
        self.assertTrue(response.json()["items"][0]["source_url"].startswith("https://commons.wikimedia.org/"))


if __name__ == "__main__":
    unittest.main()
