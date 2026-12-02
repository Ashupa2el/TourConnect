import unittest
import pandas as pd
from src.hotel_filters import filter_hotel_listings


class HotelFilterTests(unittest.TestCase):
    def setUp(self):
        self.hotels = pd.DataFrame([
            {"Hotel_Name": "Agonda Waves", "City": "Agonda", "State": "Goa", "Price_Per_Night_INR": None, "Rating_5_Scale": 4.1, "Source_Platform": "Booking.com"},
            {"Hotel_Name": "Dunhill Beach Resort", "City": "Agonda", "State": "Goa", "Price_Per_Night_INR": None, "Rating_5_Scale": 4.2, "Source_Platform": "Booking.com"},
            {"Hotel_Name": "Jaipur Stay", "City": "Jaipur", "State": "Rajasthan", "Price_Per_Night_INR": 3500, "Rating_5_Scale": 4.4, "Source_Platform": "MakeMyTrip"},
            {"Hotel_Name": "Delhi Inn", "City": "Delhi", "State": "Delhi", "Price_Per_Night_INR": 7500, "Rating_5_Scale": 3.8, "Source_Platform": "MakeMyTrip"},
        ])

    def test_agonda_unpriced_records_are_counted(self):
        result, info = filter_hotel_listings(self.hotels, city="Agonda", sources=["Booking.com"], use_price=True, max_price=10000)
        self.assertTrue(result.empty)
        self.assertEqual(info["before_price_filter"], 2)
        self.assertEqual(info["priced_before_price_filter"], 0)
        self.assertEqual(info["unpriced_before_price_filter"], 2)

    def test_disabling_price_filter_shows_unpriced_records(self):
        result, info = filter_hotel_listings(self.hotels, city="Agonda", sources=["Booking.com"], use_price=False)
        self.assertEqual(len(result), 2)
        self.assertEqual(info["unpriced_before_price_filter"], 2)

    def test_price_and_rating_filters_work(self):
        result, _ = filter_hotel_listings(self.hotels, state="Rajasthan", use_price=True, max_price=4000, min_rating=4.0)
        self.assertEqual(result["Hotel_Name"].tolist(), ["Jaipur Stay"])

    def test_source_filter_can_return_empty(self):
        result, info = filter_hotel_listings(self.hotels, sources=[])
        self.assertTrue(result.empty)
        self.assertEqual(info["before_price_filter"], 0)

    def test_search_is_case_insensitive(self):
        result, _ = filter_hotel_listings(self.hotels, search="BEACH")
        self.assertEqual(result["Hotel_Name"].tolist(), ["Dunhill Beach Resort"])


if __name__ == "__main__":
    unittest.main()
