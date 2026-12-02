import sys
from pathlib import Path
import unittest
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
from src.hotel_utils import prepare_hotel_display_types


class TestHotelTypeDecoding(unittest.TestCase):
    def setUp(self):
        self.source = pd.DataFrame({
            "Source_Platform": ["Booking.com", "Booking.com", "Booking.com", "Cleartrip", "MakeMyTrip"],
            "Property_Type": ["204", "206", "220", "Guest_house", "Resort"],
        })

    def test_booking_numeric_codes_become_readable_labels(self):
        result = prepare_hotel_display_types(self.source)
        self.assertEqual(result["Property_Type"].tolist(), [
            "Hotel", "Resort", "Holiday Home", "Guest House", "Resort"
        ])

    def test_original_values_and_codes_are_preserved(self):
        result = prepare_hotel_display_types(self.source)
        self.assertEqual(result.loc[0, "Property_Type_Original"], "204")
        self.assertEqual(int(result.loc[0, "Property_Type_Code"]), 204)
        self.assertTrue(pd.isna(result.loc[3, "Property_Type_Code"]))

    def test_decoding_is_idempotent(self):
        once = prepare_hotel_display_types(self.source)
        twice = prepare_hotel_display_types(once)
        self.assertEqual(once["Property_Type"].tolist(), twice["Property_Type"].tolist())
        self.assertEqual(int(twice.loc[1, "Property_Type_Code"]), 206)


if __name__ == "__main__":
    unittest.main(verbosity=2)
