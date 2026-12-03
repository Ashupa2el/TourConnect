import unittest
from unittest.mock import patch

from src.live_data import (
    is_reusable_commons_license,
    weather_description,
    weather_icon,
    score_commons_title_relevance,
    select_geocoding_result,
    resolve_indian_city,
    score_commons_title_relevance,
    _build_photo_candidates,
    is_allowed_commons_image_url,
    find_commons_photo_candidates,
)


class LiveDataHelperTests(unittest.TestCase):
    def test_weather_code_descriptions(self):
        self.assertEqual(weather_description(0), "Clear sky")
        self.assertEqual(weather_description(95), "Thunderstorm")
        self.assertEqual(weather_description(12345), "Conditions unavailable")

    def test_weather_icons(self):
        self.assertEqual(weather_icon(0), "wb_sunny")
        self.assertEqual(weather_icon(65), "rainy")
        self.assertEqual(weather_icon(None), "thermostat")

    def test_commons_reuse_licenses(self):
        self.assertTrue(is_reusable_commons_license("CC BY-SA 4.0"))
        self.assertTrue(is_reusable_commons_license("CC0 1.0"))
        self.assertTrue(is_reusable_commons_license("Public domain"))

    def test_commons_restricted_or_unknown_licenses_rejected(self):
        self.assertFalse(is_reusable_commons_license("CC BY-NC 4.0"))
        self.assertFalse(is_reusable_commons_license("CC BY-ND 4.0"))
        self.assertFalse(is_reusable_commons_license("Unknown"))
        self.assertFalse(is_reusable_commons_license(""))

    def test_commons_title_relevance_accepts_matching_landmark_anchor(self):
        score = score_commons_title_relevance("Hawa Mahal", "File:Hawa Mahal Jaipur 2019.jpg")
        self.assertEqual(score, 1.0)

    def test_commons_title_relevance_rejects_unrelated_city_photo(self):
        score = score_commons_title_relevance("India Gate", "File:Temple festival in Hyderabad.jpg")
        self.assertEqual(score, 0.0)

    def test_commons_title_relevance_accepts_common_landmark_alias(self):
        score = score_commons_title_relevance("Golden Temple", "File:Golden Temple (Harmandir Sahib).jpg")
        self.assertEqual(score, 1.0)

    def test_single_generic_word_is_not_enough_to_select_a_photo(self):
        score = score_commons_title_relevance("Temple", "File:Temple in Varanasi.jpg")
        self.assertEqual(score, 0.0)

    def test_geocoder_selects_delhi_nct_for_delhi_request(self):
        results = [
            {"name": "Delhi", "admin1": "National Capital Territory of Delhi", "latitude": 28.61,
             "longitude": 77.20, "feature_code": "PPLC", "population": 1000000},
            {"name": "Delhi", "admin1": "Uttar Pradesh", "latitude": 27.0,
             "longitude": 78.0, "feature_code": "PPL", "population": 1000},
        ]
        chosen = select_geocoding_result(results, "Delhi", "Delhi")
        self.assertIsNotNone(chosen)
        self.assertEqual(chosen["admin1"], "National Capital Territory of Delhi")

    @patch("src.live_data._get_json", return_value={"results": []})
    def test_delhi_uses_labelled_city_centre_fallback_if_geocoder_has_no_match(self, mock_get):
        place = resolve_indian_city("Delhi", "Delhi")
        self.assertAlmostEqual(place["latitude"], 28.6139, places=3)
        self.assertAlmostEqual(place["longitude"], 77.2090, places=3)
        self.assertIn("approximate", place["location_source"])
        self.assertEqual(place["country"], "India")
        self.assertGreaterEqual(mock_get.call_count, 1)

    def test_delhi_name_with_repeated_state_qualifier_uses_fallback(self):
        with patch("src.live_data._get_json", return_value={"results": []}):
            place = resolve_indian_city("Delhi, Delhi", "Delhi")
        self.assertAlmostEqual(place["latitude"], 28.6139, places=3)
        self.assertAlmostEqual(place["longitude"], 77.2090, places=3)
        self.assertIn("approximate", place["location_source"])

    def test_legacy_city_aliases_resolve_to_the_canonical_city(self):
        cases = [("Bombay", "Maharashtra", 19.0760), ("Madras", "Tamil Nadu", 13.0827),
                 ("Vizag", "Andhra Pradesh", 17.6868)]
        with patch("src.live_data._get_json", return_value={"results": []}):
            for city, state, expected_latitude in cases:
                with self.subTest(city=city):
                    place = resolve_indian_city(city, state)
                    self.assertAlmostEqual(place["latitude"], expected_latitude, places=3)
                    self.assertEqual(place["country"], "India")

    def test_unknown_city_does_not_receive_invented_coordinates(self):
        with patch("src.live_data._get_json", return_value={"results": []}):
            from src.live_data import resolve_indian_city
            with self.assertRaises(LookupError):
                resolve_indian_city("Unknown Place", "Unknown State")

    def test_wikimedia_thumbnail_host_is_allowed_and_unrelated_hosts_are_rejected(self):
        self.assertTrue(is_allowed_commons_image_url(
            "https://thumb.wikimedia.org/wikipedia/commons/thumb/example/960px-example.jpg"
        ))
        self.assertTrue(is_allowed_commons_image_url(
            "https://upload.wikimedia.org/wikipedia/commons/example.jpg"
        ))
        self.assertFalse(is_allowed_commons_image_url("http://thumb.wikimedia.org/example.jpg"))
        self.assertFalse(is_allowed_commons_image_url("https://example.com/image.jpg"))
        self.assertFalse(is_allowed_commons_image_url("https://thumb.wikimedia.org.evil.test/image.jpg"))

    def test_curated_charminar_photo_works_for_full_city_landmark_query(self):
        candidates = find_commons_photo_candidates("Charminar Hyderabad")
        self.assertEqual(len(candidates), 1)
        self.assertIn("Charminar", candidates[0]["subject"])
        self.assertEqual(candidates[0]["artist"], "Rishi Gupta")
        self.assertEqual(candidates[0]["license"], "CC BY-SA 3.0")


    def test_gallery_search_keeps_curated_photo_first_and_adds_relevant_alternates(self):
        alternate = {
            "title": "File:Taj Mahal Agra sunrise view.jpg",
            "imageinfo": [{
                "width": 1920, "height": 1080,
                "thumburl": "https://upload.wikimedia.org/wikipedia/commons/taj-sunrise.jpg",
                "descriptionurl": "https://commons.wikimedia.org/wiki/File:Taj_Mahal_Agra_sunrise_view.jpg",
                "extmetadata": {
                    "LicenseShortName": {"value": "CC BY-SA 4.0"},
                    "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-sa/4.0/"},
                    "Artist": {"value": "Example Photographer"},
                },
            }],
        }
        with patch("src.live_data._curated_commons_candidates", return_value=[]):
            with patch("src.live_data._commons_candidates", side_effect=[[alternate], []]):
                candidates = find_commons_photo_candidates(
                    "Taj Mahal", max_candidates=3, include_alternates=True
                )
        self.assertGreaterEqual(len(candidates), 2)
        self.assertEqual(candidates[0]["curated"], "true")
        self.assertIn("Taj Mahal", candidates[0]["subject"])
        self.assertEqual(candidates[1]["title"], alternate["title"])
        self.assertEqual(candidates[1]["artist"], "Example Photographer")

    def test_curated_radhanagar_photo_is_available(self):
        candidates = find_commons_photo_candidates("Radhanagar Beach")
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["artist"], "Pinaki HK Ghosh")

    def test_limestone_compound_matches_baratang_file_title(self):
        score = score_commons_title_relevance(
            "Limestone Caves Baratang Island",
            "File:Lime Stone Caves, Baratang Island, Andaman, India.JPG",
        )
        self.assertEqual(score, 1.0)

    def test_portrait_commons_photograph_is_accepted_when_otherwise_valid(self):
        page = {
            "title": "File:Charminar in Hyderabad, India.jpg",
            "imageinfo": [{
                "width": 500, "height": 667,
                "thumburl": "https://upload.wikimedia.org/wikipedia/commons/thumb/example.jpg",
                "descriptionurl": "https://commons.wikimedia.org/wiki/File:Charminar_in_Hyderabad,_India.jpg",
                "extmetadata": {
                    "LicenseShortName": {"value": "CC BY-SA 4.0"},
                    "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-sa/4.0/"},
                    "Artist": {"value": "Example Photographer"},
                },
            }],
        }
        candidates = _build_photo_candidates("Charminar Hyderabad", [page])
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0][1]["title"], page["title"])

    @patch("src.live_data._get_json", return_value={"results": []})
    def test_baratang_uses_labelled_approximate_coordinates(self, mock_get):
        place = resolve_indian_city("Baratang Island", "Andaman and Nicobar Islands")
        self.assertAlmostEqual(place["latitude"], 12.1540, places=3)
        self.assertAlmostEqual(place["longitude"], 92.7730, places=3)
        self.assertIn("approximate", place["location_source"])
        self.assertEqual(place["country"], "India")
        self.assertGreaterEqual(mock_get.call_count, 1)


    def test_sabarmati_curated_gallery_does_not_depend_on_live_search(self):
        with patch("src.live_data._curated_commons_candidates", side_effect=AssertionError("live API should not run")):
            with patch("src.live_data._commons_candidates", side_effect=AssertionError("live API should not run")):
                candidates = find_commons_photo_candidates(
                    "Sabarmati Ashram", max_candidates=9, include_alternates=True,
                )
        self.assertEqual(len(candidates), 3)
        self.assertTrue(all(item.get("curated") == "true" for item in candidates))

    def test_visible_recommendation_destinations_have_curated_commons_gallery_titles(self):
        from src.live_data import CURATED_COMMONS_FILE_TITLES
        expected = {
            "Papikondalu": 3,
            "Cubbon Park": 3,
            "Jog Falls": 3,
            "Abbey Falls": 3,
        }
        for search_term, expected_count in expected.items():
            with self.subTest(attraction=search_term):
                titles = CURATED_COMMONS_FILE_TITLES[search_term.casefold()]
                self.assertEqual(len(titles), expected_count)
                self.assertTrue(all(title.lower().endswith((".jpg", ".jpeg", ".png")) for title in titles))

    def test_recommendation_galleries_use_three_curated_photos_without_live_search(self):
        from src.curated_photos import COMMONS_LICENSES

        search_terms = (
            "Papikondalu Rajahmundry Andhra Pradesh",
            "Cubbon Park Bengaluru Karnataka",
            "Jog Falls Shivamogga Karnataka",
            "Abbey Falls Madikeri Karnataka",
            "Sabarmati Ashram Ahmedabad",
        )
        for search_term in search_terms:
            with self.subTest(attraction=search_term):
                with patch("src.live_data._curated_commons_candidates", side_effect=AssertionError("curated gallery should not need a metadata lookup")):
                    with patch("src.live_data._commons_candidates", side_effect=AssertionError("curated gallery should not need dynamic search")):
                        candidates = find_commons_photo_candidates(
                            search_term, max_candidates=3, include_alternates=True,
                        )
                self.assertEqual(len(candidates), 3)
                self.assertEqual(len({item["image_url"] for item in candidates}), 3)
                self.assertTrue(all(item["curated"] == "true" for item in candidates))
                for item in candidates:
                    self.assertIn(item["license"], COMMONS_LICENSES)
                    self.assertEqual(item["license_url"], COMMONS_LICENSES[item["license"]])
                    self.assertTrue(item["artist"])
                    self.assertTrue(item["source_url"].startswith("https://commons.wikimedia.org/wiki/File:"))


if __name__ == "__main__":
    unittest.main()
