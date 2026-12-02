import os
import tempfile
import unittest
from unittest.mock import patch

from src.photo_cache import (
    get_commons_photo, get_commons_image, get_commons_photo_gallery,
    clear_photo_cache, clear_image_cache, cache_stats,
)


class PersistentPhotoCacheTests(unittest.TestCase):
    def tearDown(self):
        clear_photo_cache()
        clear_image_cache()

    @staticmethod
    def _photo(title="File:Example Landmark.jpg", image_url=None):
        return {
            "image_url": image_url or "https://upload.wikimedia.org/wikipedia/commons/example.jpg",
            "source_url": "https://commons.wikimedia.org/wiki/File:Example_Landmark.jpg",
            "license": "CC BY-SA 4.0",
            "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
            "artist": "Example Artist",
            "title": title,
            "subject": "Example Landmark",
        }

    def test_photo_metadata_and_verified_bytes_survive_memory_cache_clear(self):
        photo = self._photo()
        image_bytes = b"\xff\xd8\xff" + b"verified-jpeg-bytes"
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"ITE_PHOTO_CACHE_DIR": tmp}):
                with patch("src.photo_cache.find_commons_photo_candidates", return_value=[photo]) as finder:
                    with patch("src.photo_cache.fetch_commons_image", return_value=image_bytes) as fetcher:
                        first = get_commons_photo("Example Landmark")
                        self.assertEqual(first, photo)
                        self.assertEqual(finder.call_count, 1)
                        self.assertEqual(fetcher.call_count, 1)
                clear_photo_cache()
                clear_image_cache()
                with patch("src.photo_cache.find_commons_photo_candidates", side_effect=AssertionError("unexpected API lookup")):
                    with patch("src.photo_cache.fetch_commons_image", side_effect=AssertionError("unexpected image download")):
                        second = get_commons_photo("Example Landmark")
                        second_bytes = get_commons_image(photo["image_url"])
                self.assertEqual(second, photo)
                self.assertEqual(second_bytes, image_bytes)

    def test_unavailable_first_candidate_falls_back_to_next_matching_candidate(self):
        first = self._photo("File:Example Landmark first.jpg", "https://upload.wikimedia.org/wikipedia/commons/first.jpg")
        second = self._photo("File:Example Landmark second.jpg", "https://upload.wikimedia.org/wikipedia/commons/second.jpg")
        good_bytes = b"\xff\xd8\xff" + b"second-candidate"
        with patch.dict(os.environ, {"ITE_PHOTO_CACHE_DIR": tempfile.mkdtemp()}):
            with patch("src.photo_cache.find_commons_photo_candidates", return_value=[first, second]):
                with patch("src.photo_cache.fetch_commons_image", side_effect=[None, good_bytes]) as fetcher:
                    selected = get_commons_photo("Example Landmark")
        self.assertEqual(selected, second)
        self.assertEqual(fetcher.call_count, 2)
        self.assertEqual(get_commons_image(second["image_url"]), good_bytes)

    def test_unavailable_curated_photo_falls_back_to_dynamic_commons_candidate(self):
        curated = self._photo("File:Verified Landmark.jpg", "https://thumb.wikimedia.org/wikipedia/commons/curated.jpg")
        curated["curated"] = "true"
        dynamic = self._photo("File:Verified Landmark at sunset.jpg", "https://upload.wikimedia.org/wikipedia/commons/dynamic.jpg")
        good_bytes = b"\xff\xd8\xff" + b"dynamic-verified-jpeg"
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"ITE_PHOTO_CACHE_DIR": tmp}):
                with patch("src.photo_cache.find_commons_photo_candidates", side_effect=[[curated], [dynamic]]) as finder:
                    with patch("src.photo_cache.fetch_commons_image", side_effect=[None, good_bytes]) as fetcher:
                        selected = get_commons_photo("Verified Landmark")
        self.assertEqual(selected, dynamic)
        self.assertEqual(finder.call_count, 2)
        self.assertTrue(finder.call_args_list[1].kwargs.get("skip_curated"))
        self.assertEqual(fetcher.call_count, 2)


    def test_gallery_returns_three_distinct_verified_photos(self):
        photos = [
            self._photo("File:Example Landmark north.jpg", "https://upload.wikimedia.org/wikipedia/commons/north.jpg"),
            self._photo("File:Example Landmark south.jpg", "https://upload.wikimedia.org/wikipedia/commons/south.jpg"),
            self._photo("File:Example Landmark east.jpg", "https://upload.wikimedia.org/wikipedia/commons/east.jpg"),
        ]
        image_bytes = b"\xff\xd8\xff" + b"validated-gallery-jpeg"
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"ITE_PHOTO_CACHE_DIR": tmp}):
                with patch("src.photo_cache.find_commons_photo_candidates", return_value=photos) as finder:
                    with patch("src.photo_cache.fetch_commons_image", return_value=image_bytes) as fetcher:
                        result = get_commons_photo_gallery("Example Landmark", max_photos=3)
        self.assertEqual(result, photos)
        self.assertEqual(len({photo["image_url"] for photo in result}), 3)
        self.assertTrue(finder.call_args.kwargs.get("include_alternates"))
        self.assertEqual(finder.call_args.kwargs.get("max_candidates"), 9)
        self.assertEqual(fetcher.call_count, 3)

    def test_visible_recommendation_places_get_three_curated_byte_verified_photos(self):
        from src.live_data import find_commons_photo_candidates as real_finder

        search_terms = (
            "Papikondalu Rajahmundry Andhra Pradesh",
            "Cubbon Park Bengaluru Karnataka",
            "Jog Falls Shivamogga Karnataka",
            "Abbey Falls Madikeri Karnataka",
            "Sabarmati Ashram Ahmedabad",
        )
        image_bytes = b"\xff\xd8\xff" + b"verified-curated-photo-bytes"
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"ITE_PHOTO_CACHE_DIR": tmp}):
                with patch("src.photo_cache.find_commons_photo_candidates", side_effect=real_finder):
                    with patch("src.photo_cache.fetch_commons_image", return_value=image_bytes) as fetcher:
                        for search_term in search_terms:
                            with self.subTest(attraction=search_term):
                                gallery = get_commons_photo_gallery(search_term, max_photos=3)
                                self.assertEqual(len(gallery), 3)
                                self.assertEqual(len({photo["image_url"] for photo in gallery}), 3)
                                self.assertTrue(all(photo.get("curated") == "true" for photo in gallery))
                                self.assertTrue(all(photo.get("artist") for photo in gallery))
                                self.assertTrue(all(photo.get("license_url") for photo in gallery))
        self.assertEqual(fetcher.call_count, len(search_terms) * 3)

    def test_gallery_skips_failed_candidates_and_keeps_later_verified_photos(self):
        photos = [
            self._photo("File:Example Landmark bad.jpg", "https://upload.wikimedia.org/wikipedia/commons/bad.jpg"),
            self._photo("File:Example Landmark good one.jpg", "https://upload.wikimedia.org/wikipedia/commons/good-one.jpg"),
            self._photo("File:Example Landmark good two.jpg", "https://upload.wikimedia.org/wikipedia/commons/good-two.jpg"),
        ]
        good_bytes = b"\xff\xd8\xff" + b"verified-jpeg"
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"ITE_PHOTO_CACHE_DIR": tmp}):
                with patch("src.photo_cache.find_commons_photo_candidates", return_value=photos):
                    with patch("src.photo_cache.fetch_commons_image", side_effect=[None, good_bytes, good_bytes]) as fetcher:
                        result = get_commons_photo_gallery("Example Landmark", max_photos=2)
        self.assertEqual([photo["image_url"] for photo in result], [photos[1]["image_url"], photos[2]["image_url"]])
        self.assertEqual(fetcher.call_count, 3)

    def test_gallery_cache_reuses_verified_image_bytes_without_searching_again(self):
        photos = [
            self._photo("File:Example Landmark one.jpg", "https://upload.wikimedia.org/wikipedia/commons/gallery-one.jpg"),
            self._photo("File:Example Landmark two.jpg", "https://upload.wikimedia.org/wikipedia/commons/gallery-two.jpg"),
        ]
        image_bytes = b"\xff\xd8\xff" + b"gallery-cache-bytes"
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"ITE_PHOTO_CACHE_DIR": tmp}):
                with patch("src.photo_cache.find_commons_photo_candidates", return_value=photos) as finder:
                    with patch("src.photo_cache.fetch_commons_image", return_value=image_bytes):
                        first = get_commons_photo_gallery("Example Landmark", max_photos=2)
                with patch("src.photo_cache.find_commons_photo_candidates", side_effect=AssertionError("unexpected Commons lookup")):
                    with patch("src.photo_cache.fetch_commons_image", side_effect=AssertionError("unexpected image download")):
                        second = get_commons_photo_gallery("Example Landmark", max_photos=2)
        self.assertEqual(first, second)
        self.assertEqual(finder.call_count, 1)
        self.assertGreaterEqual(cache_stats()["gallery_success"], 1)

    def test_empty_gallery_has_short_negative_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"ITE_PHOTO_CACHE_DIR": tmp}):
                with patch("src.photo_cache.find_commons_photo_candidates", return_value=[]) as finder:
                    self.assertEqual(get_commons_photo_gallery("No matching landmark"), [])
                    self.assertEqual(get_commons_photo_gallery("No matching landmark"), [])
        self.assertEqual(finder.call_count, 1)
        self.assertEqual(cache_stats()["gallery_misses"], 1)

    def test_metadata_is_not_cached_when_no_candidate_image_can_be_verified(self):
        photo = self._photo()
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"ITE_PHOTO_CACHE_DIR": tmp}):
                with patch("src.photo_cache.find_commons_photo_candidates", return_value=[photo]):
                    with patch("src.photo_cache.fetch_commons_image", return_value=None):
                        self.assertIsNone(get_commons_photo("Example Landmark"))
                self.assertFalse(list(__import__("pathlib").Path(tmp).glob("photo_*.json")))


if __name__ == "__main__":
    unittest.main()
