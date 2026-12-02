from __future__ import annotations

import unittest
from urllib.parse import urlparse

from src.curated_photos import (
    COMMONS_LICENSES, CURATED_PHOTOS, PHOTO_ALIASES, PHOTO_GALLERY_ALIASES, curated_photo_candidates,
)


class CuratedPhotoCatalogueTests(unittest.TestCase):
    def test_every_curated_photo_has_complete_attribution(self):
        required = {"image_url", "source_url", "license", "license_url", "artist", "title", "subject", "width", "height"}
        for photo_id, photo in CURATED_PHOTOS.items():
            with self.subTest(photo=photo_id):
                self.assertTrue(required.issubset(photo))
                self.assertTrue(photo["artist"].strip())
                self.assertTrue(photo["subject"].strip())
                self.assertTrue(photo["source_url"].startswith("https://commons.wikimedia.org/wiki/File:"))
                self.assertEqual(photo["license_url"], COMMONS_LICENSES[photo["license"]])

    def test_thumbnail_urls_use_allowed_current_commons_host_and_standard_size(self):
        for photo_id, photo in CURATED_PHOTOS.items():
            with self.subTest(photo=photo_id):
                parsed = urlparse(photo["image_url"])
                self.assertEqual(parsed.scheme, "https")
                self.assertEqual(parsed.hostname, "thumb.wikimedia.org")
                self.assertIn("/960px-", parsed.path)

    def test_aliases_only_reference_existing_catalogue_entries(self):
        for alias, photo_id in PHOTO_ALIASES.items():
            with self.subTest(alias=alias):
                self.assertIn(photo_id, CURATED_PHOTOS)
                candidates = curated_photo_candidates(alias)
                self.assertEqual(len(candidates), 1)
                self.assertEqual(candidates[0]["curated"], "true")

    def test_gallery_aliases_only_reference_existing_catalogue_entries(self):
        for alias, photo_ids in PHOTO_GALLERY_ALIASES.items():
            with self.subTest(alias=alias):
                self.assertEqual(len(photo_ids), 3)
                self.assertEqual(len(set(photo_ids)), 3)
                for photo_id in photo_ids:
                    self.assertIn(photo_id, CURATED_PHOTOS)

    def test_each_visible_recommendation_has_three_distinct_attributed_photos(self):
        expected_queries = (
            "Papikondalu Rajahmundry Andhra Pradesh",
            "Papikondalu",
            "Cubbon Park",
            "Cubbon Park Bengaluru Karnataka",
            "Jog Falls",
            "Jog Falls Shivamogga Karnataka",
            "Abbey Falls",
            "Abbey Falls Madikeri Karnataka",
        )
        for query in expected_queries:
            photos = curated_photo_candidates(query)
            with self.subTest(query=query):
                self.assertEqual(len(photos), 3)
                self.assertEqual(len({photo["image_url"] for photo in photos}), 3)
                self.assertEqual(len({photo["source_url"] for photo in photos}), 3)
                for photo in photos:
                    self.assertEqual(photo["curated"], "true")
                    self.assertEqual(photo["license_url"], COMMONS_LICENSES[photo["license"]])
                    self.assertTrue(photo["artist"])
                    self.assertTrue(photo["source_url"].startswith(
                        "https://commons.wikimedia.org/wiki/File:"
                    ))
                    self.assertTrue(photo["image_url"].startswith(
                        "https://thumb.wikimedia.org/"
                    ))

    def test_unmapped_generic_query_does_not_select_an_arbitrary_photo(self):
        self.assertEqual(curated_photo_candidates("temple"), [])
        self.assertEqual(curated_photo_candidates("random Indian city"), [])


    def test_sabarmati_ashram_has_three_unique_attributed_curated_photos(self):
        photos = curated_photo_candidates("Sabarmati Ashram Ahmedabad")
        self.assertEqual(len(photos), 3)
        self.assertEqual(len({photo["image_url"] for photo in photos}), 3)
        for photo in photos:
            with self.subTest(title=photo["title"]):
                self.assertTrue(photo["image_url"].startswith("https://thumb.wikimedia.org/"))
                self.assertTrue(photo["source_url"].startswith("https://commons.wikimedia.org/wiki/File:"))
                self.assertEqual(photo["license"], "CC BY-SA 4.0")
                self.assertTrue(photo["artist"])
                self.assertTrue(photo["license_url"])


if __name__ == "__main__":
    unittest.main()
