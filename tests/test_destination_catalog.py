import unittest
import pandas as pd

from src.destination_catalog import CITY_PROFILES, attraction_photo_query_variants, best_destination_photo_query, destination_profile


class DestinationCatalogPhotoTests(unittest.TestCase):
    def test_baratang_uses_limestone_caves_as_specific_anchor(self):
        profile = destination_profile("Baratang Island", "Andaman and Nicobar Islands")
        self.assertEqual(profile["anchor"], "Limestone Caves Baratang Island")
        self.assertEqual(
            best_destination_photo_query("Baratang Island", "Andaman and Nicobar Islands"),
            "Limestone Caves Baratang Island",
        )

    def test_rann_utsav_uses_the_surrounding_rann_landscape_as_its_photo_anchor(self):
        from src.destination_catalog import attraction_photo_query_variants, attraction_photo_query
        self.assertEqual(attraction_photo_query("Rann Utsav", "Rann of Kutch", "Gujarat"), "Rann of Kutch")

    def test_unknown_city_uses_best_rated_catalogue_attraction(self):
        frame = pd.DataFrame([
            {"city": "Test City", "state": "Test State", "attraction_name": "River Walk", "google_rating": 3.9},
            {"city": "Test City", "state": "Test State", "attraction_name": "Ancient Observatory", "google_rating": 4.8},
        ])
        query = best_destination_photo_query("Test City", "Test State", frame)
        self.assertEqual(query, "Ancient Observatory")

    def test_unknown_city_without_catalogue_records_has_no_generic_photo_query(self):
        frame = pd.DataFrame([
            {"city": "Other City", "state": "Other State", "attraction_name": "Other Place", "google_rating": 4.0},
        ])
        self.assertEqual(best_destination_photo_query("No Data City", "No Data State", frame), "")

    def test_curated_destination_anchor_wins_over_catalogue_fallback(self):
        frame = pd.DataFrame([
            {"city": "Delhi", "state": "Delhi", "attraction_name": "Other Delhi Place", "google_rating": 5.0},
        ])
        self.assertEqual(best_destination_photo_query("Delhi", "Delhi", frame), "India Gate")


    def test_photo_query_variants_keep_anchor_then_add_source_name_and_location(self):
        variants = attraction_photo_query_variants("Sabarmati Ashram", "Ahmedabad", "Gujarat")
        self.assertEqual(variants[0], "Sabarmati Ashram")
        self.assertIn("Sabarmati Ashram Ahmedabad", variants)
        self.assertIn("Sabarmati Ashram Ahmedabad Gujarat", variants)
        self.assertEqual(len(variants), len({value.casefold() for value in variants}))

    def test_destination_profile_icons_are_material_symbol_names(self):
        for city, profile in CITY_PROFILES.items():
            with self.subTest(city=city):
                self.assertRegex(profile.get("icon", ""), r"^[a-z][a-z0-9_]*$")


if __name__ == "__main__":
    unittest.main()
