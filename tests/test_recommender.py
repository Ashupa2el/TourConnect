import sys
from pathlib import Path
import unittest
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
from src.recommender import AttractionRecommender


class TestAttractionRecommender(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = pd.read_csv(PROJECT_ROOT / "data" / "attractions_clean.csv")
        cls.model = AttractionRecommender(cls.data)

    def test_returns_requested_number_or_less(self):
        result = self.model.recommend(interests=["Historical"], max_budget=100000, top_n=5)
        self.assertGreater(len(result), 0)
        self.assertLessEqual(len(result), 5)
        self.assertIn("similarity_score", result.columns)

    def test_city_filter(self):
        result = self.model.recommend(interests=["Historical"], city="Delhi", max_budget=100000, top_n=10)
        self.assertTrue(result["city"].str.casefold().eq("delhi").all())

    def test_budget_filter(self):
        budget = 50
        result = self.model.recommend(interests=["Religious"], max_budget=budget, top_n=20)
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
