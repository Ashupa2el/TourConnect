import unittest
import pandas as pd

from src.destination_guide import filter_destination_records, destination_metrics


class DestinationGuideTests(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame([
            {"city": "Jaipur", "state": "Rajasthan", "attraction_name": "Hawa Mahal",
             "google_rating": 4.7, "attraction_type": "Palace"},
            {"city": "JAIPUR", "state": "rajasthan", "attraction_name": "Amber Fort",
             "google_rating": "4.5", "attraction_type": "Fort"},
            {"city": "Jaipur", "state": "Delhi", "attraction_name": "Other Jaipur",
             "google_rating": 4.0, "attraction_type": "Other"},
            {"city": None, "state": "Rajasthan", "attraction_name": "Missing city",
             "google_rating": None, "attraction_type": None},
        ])

    def test_city_and_state_match_case_insensitively(self):
        result = filter_destination_records(self.frame, "jaipur", "RAJASTHAN", "city", "state")
        self.assertEqual(len(result), 2)
        self.assertEqual(set(result["attraction_name"]), {"Hawa Mahal", "Amber Fort"})

    def test_missing_city_or_state_does_not_match(self):
        result = filter_destination_records(self.frame, "", "Rajasthan", "city", "state")
        self.assertTrue(result.empty)

    def test_missing_columns_returns_empty_frame(self):
        result = filter_destination_records(self.frame, "Jaipur", "Rajasthan", "unknown", "state")
        self.assertTrue(result.empty)

    def test_empty_frame_returns_empty_frame(self):
        result = filter_destination_records(self.frame.iloc[0:0], "Jaipur", "Rajasthan", "city", "state")
        self.assertTrue(result.empty)

    def test_metrics_use_available_values_only(self):
        result = destination_metrics(self.frame.iloc[:2])
        self.assertEqual(result["attraction_count"], 2)
        self.assertEqual(result["average_rating"], 4.6)
        self.assertEqual(result["categories"], ["Fort", "Palace"])

    def test_empty_metrics(self):
        result = destination_metrics(self.frame.iloc[0:0])
        self.assertEqual(result["attraction_count"], 0)
        self.assertIsNone(result["average_rating"])


if __name__ == "__main__":
    unittest.main()
