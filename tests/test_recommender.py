import unittest
import pandas as pd

from src.recommender import AttractionRecommender


class TestAttractionRecommender(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Small deterministic fixture: tests should not depend on redistributing
        # the project's third-party attraction CSV with the source-code patch.
        cls.data = pd.DataFrame([
            {"attraction_id": "A1", "attraction_name": "Red Fort", "city": "Delhi", "state": "Delhi",
             "attraction_type": "Fort", "significance": "Historical architecture and Mughal heritage",
             "best_time_to_visit": "Morning", "entrance_fee_inr": 35, "google_rating": 4.5},
            {"attraction_id": "A2", "attraction_name": "Qutub Minar", "city": "Delhi", "state": "Delhi",
             "attraction_type": "Monument", "significance": "Historical monument and architecture",
             "best_time_to_visit": "All", "entrance_fee_inr": 40, "google_rating": 4.6},
            {"attraction_id": "A3", "attraction_name": "Lotus Temple", "city": "Delhi", "state": "Delhi",
             "attraction_type": "Temple", "significance": "Religious and peaceful spiritual place",
             "best_time_to_visit": "Afternoon", "entrance_fee_inr": 0, "google_rating": 4.4},
            {"attraction_id": "A4", "attraction_name": "Taj Mahal", "city": "Agra", "state": "Uttar Pradesh",
             "attraction_type": "Monument", "significance": "Historical architecture and Mughal heritage",
             "best_time_to_visit": "Morning", "entrance_fee_inr": 50, "google_rating": 4.8},
            {"attraction_id": "A5", "attraction_name": "Prem Mandir", "city": "Vrindavan", "state": "Uttar Pradesh",
             "attraction_type": "Temple", "significance": "Religious and spiritual place",
             "best_time_to_visit": "Evening", "entrance_fee_inr": 0, "google_rating": 4.7},
            {"attraction_id": "A6", "attraction_name": "Cubbon Park", "city": "Bengaluru", "state": "Karnataka",
             "attraction_type": "Park", "significance": "Nature and outdoor recreation",
             "best_time_to_visit": "Morning", "entrance_fee_inr": 0, "google_rating": 4.3},
        ])
        cls.model = AttractionRecommender(cls.data)

    def test_returns_requested_number_or_less(self):
        result = self.model.recommend(interests=["Historical"], max_budget=100000, top_n=3)
        self.assertGreater(len(result), 0)
        self.assertLessEqual(len(result), 3)
        self.assertIn("similarity_score", result.columns)

    def test_city_filter(self):
        result = self.model.recommend(interests=["Historical"], city="Delhi", max_budget=100000, top_n=10)
        self.assertTrue(result["city"].str.casefold().eq("delhi").all())

    def test_budget_filter(self):
        budget = 40
        result = self.model.recommend(interests=["Historical"], max_budget=budget, top_n=20)
        fees = pd.to_numeric(result["entrance_fee_inr"], errors="coerce")
        self.assertTrue(fees.le(budget).all())

    def test_time_filter_allows_selected_time_or_all(self):
        result = self.model.recommend(
            interests=["Historical"], preferred_time="Morning", max_budget=100000, top_n=20
        )
        values = result["best_time_to_visit"].fillna("").str.casefold()
        self.assertTrue(values.isin(["morning", "all"]).all())

    def test_empty_query_raises(self):
        with self.assertRaises(ValueError):
            self.model.recommend(interests=[], attraction_types=[], keywords="")


if __name__ == "__main__":
    unittest.main(verbosity=2)
