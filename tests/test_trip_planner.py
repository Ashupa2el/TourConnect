import unittest
import pandas as pd

from src.trip_planner import build_daywise_itinerary


class TripPlannerTests(unittest.TestCase):
    def setUp(self):
        self.rows = pd.DataFrame([
            {"attraction_name": f"Place {i}", "city": "Jaipur", "google_rating": 4.5 - i / 10}
            for i in range(1, 8)
        ])

    def test_splits_ranked_results_across_days(self):
        result = build_daywise_itinerary(self.rows, number_of_days=3, attractions_per_day=2)
        self.assertEqual([len(day["attractions"]) for day in result], [2, 2, 2])
        self.assertEqual(result[0]["attractions"][0]["attraction_name"], "Place 1")

    def test_caps_results_to_days_times_attractions_per_day(self):
        result = build_daywise_itinerary(self.rows, number_of_days=2, attractions_per_day=2)
        self.assertEqual(sum(len(day["attractions"]) for day in result), 4)

    def test_empty_dataframe_returns_empty_itinerary(self):
        self.assertEqual(build_daywise_itinerary(self.rows.iloc[0:0], 3), [])

    def test_missing_values_become_none(self):
        frame = pd.DataFrame([{"attraction_name": "Place", "note": float("nan")}])
        result = build_daywise_itinerary(frame, 1)
        self.assertIsNone(result[0]["attractions"][0]["note"])

    def test_day_count_is_bounded(self):
        result = build_daywise_itinerary(self.rows, number_of_days=99, attractions_per_day=1)
        self.assertLessEqual(len(result), 14)


if __name__ == "__main__":
    unittest.main()
