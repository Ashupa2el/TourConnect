from pathlib import Path
import unittest


class AppSourceRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")

    def test_quote_plus_is_imported_before_maps_usage(self):
        self.assertIn("from urllib.parse import quote_plus", self.source)
        self.assertIn("quote_plus(f\"{place_name}, {guide_city}, {guide_state}, India\")", self.source)

    def test_deprecated_container_width_argument_is_absent(self):
        self.assertNotIn("use_container_width", self.source)

    def test_main_navigation_uses_two_rows_of_real_buttons(self):
        self.assertIn('with st.container(key="site-navigation"):', self.source)
        self.assertIn('key=f"navigation_{page_index}"', self.source)
        self.assertIn('type="primary" if page == active_page else "secondary"', self.source)
        self.assertIn('navigation_pages = PAGE_OPTIONS[row_number * 4:(row_number + 1) * 4]', self.source)
        self.assertNotIn("st.pills(", self.source)
        self.assertNotIn("st.radio(", self.source)

    def test_header_exposes_real_system_light_dark_appearance_control(self):
        self.assertIn('options=["System", "Light", "Dark"]', self.source)
        self.assertIn('key="ite_appearance_mode"', self.source)
        self.assertIn('page_css(page_palette, appearance_mode)', self.source)

    def test_only_verified_image_bytes_are_sent_to_streamlit(self):
        self.assertIn("st.image(image_bytes, width=width, alt=alt)", self.source)
        self.assertNotIn('st.image(photo["image_url"]', self.source)
        self.assertNotIn('st.image(rec_photo["image_url"]', self.source)
        self.assertNotIn('st.image(saved_photo["image_url"]', self.source)

    def test_recommendations_render_subject_matched_photo_galleries(self):
        self.assertIn("get_cached_commons_photo_galleries(rec_photo_queries, max_photos=3)", self.source)
        self.assertIn("render_commons_photo_gallery(", self.source)
        self.assertIn("globally_seen_photo_urls", self.source)

    def test_fullscreen_viewer_is_custom_dialog_with_contain_fit_image(self):
        self.assertIn('@st.dialog("Destination photo gallery", width="large")', self.source)
        self.assertIn("data:{mime};base64,", self.source)
        self.assertIn("ite-lightbox", self.source)
        self.assertIn("object-fit:contain", (Path(__file__).resolve().parents[1] / "src" / "ui_design.py").read_text(encoding="utf-8"))

    def test_photo_not_found_uses_designed_fallback_without_error_banner(self):
        self.assertNotIn("No eligible reusable photograph was found", self.source)
        self.assertIn("visual_fallback_html", self.source)

    def test_hotel_filter_keys_are_versioned_to_avoid_stale_widget_state(self):
        for key in ("hotel_use_price_filter_v19", "hotel_city_v19", "hotel_state_v19",
                    "hotel_search_v19", "hotel_max_price_v19", "hotel_min_rating_v19"):
            self.assertIn(f'key="{key}"', self.source)

    def test_hotel_price_input_appears_before_its_activation_checkbox(self):
        price_input = self.source.index('st.number_input("Maximum price per night (₹)"')
        price_checkbox = self.source.index('st.checkbox("Apply maximum listed price"')
        self.assertLess(price_input, price_checkbox)

    def test_hotel_destination_callback_uses_current_widget_key(self):
        callback_start = self.source.index("def set_hotel_destination(")
        callback_end = self.source.index("def set_services_destination(", callback_start)
        callback = self.source[callback_start:callback_end]
        self.assertIn('st.session_state["hotel_state_v19"] = state', callback)
        self.assertNotIn("hotel_state_v18", callback)

    def test_destination_photo_query_uses_real_attraction_data(self):
        self.assertIn("best_destination_photo_query", self.source)
        self.assertIn("destination_photo_anchor(guide_city, guide_state, city_attractions)", self.source)

    def test_destination_hero_photo_has_a_scoped_layout_container(self):
        self.assertIn('st.container(key="destination-hero-photo")', self.source)

    def test_explore_page_has_no_nested_city_and_feature_columns(self):
        explore_start = self.source.index('# ----------------------------- EXPLORE INDIA -----------------------------')
        guide_start = self.source.index('# ----------------------------- DESTINATION GUIDE -----------------------------')
        explore = self.source[explore_start:guide_start]
        self.assertNotIn("left, right = st.columns", explore)
        self.assertIn("for row_start in range(0, len(top_destinations), 2)", explore)
        self.assertIn("dest_cols = st.columns(2", explore)
        self.assertIn("featured_cols = st.columns(3", explore)
        self.assertNotIn("Retry unavailable destination photos", explore)

    def test_destination_guide_has_clear_attraction_facts_and_source_links(self):
        self.assertIn("attraction-facts", self.source)
        self.assertIn("Official tourism information", self.source)
        self.assertIn("View on Google Maps", self.source)

    def test_no_unverified_remote_image_urls_are_rendered_directly(self):
        # All image URLs are fetched, byte-validated and cached before st.image.
        image_calls = [line.strip() for line in self.source.splitlines() if "st.image(" in line]
        self.assertEqual(image_calls, ["st.image(image_bytes, width=width, alt=alt)"])

    def test_about_page_exposes_photo_retry_control(self):
        self.assertIn("Retry destination photographs", self.source)
        self.assertIn("clear_all_photo_caches()", self.source)

    def test_shared_photo_cache_is_versioned_outside_project_folder(self):
        cache_source = (Path(__file__).resolve().parents[1] / "src" / "photo_cache.py").read_text(encoding="utf-8")
        self.assertIn('"IndiaTourismExplorer" / "commons_v3"', cache_source)
        self.assertIn("_DISK_TTL_SECONDS = 30 * 86_400.0", cache_source)


    def test_recommendations_load_photos_for_every_visible_result(self):
        self.assertIn("photo_rows = results", self.source)
        self.assertIn("attraction_photo_query_variants(", self.source)
        self.assertNotIn("photo_rows = results.head(6)", self.source)

    def test_status_messages_use_app_owned_readable_notice_renderer(self):
        self.assertIn("def render_notice(", self.source)
        self.assertIn("class='ite-notice ite-notice--{selected_kind}'", self.source)
        self.assertIn("def render_info(", self.source)
        self.assertIn("def render_success(", self.source)
        self.assertIn("def render_warning(", self.source)
        self.assertIn("def render_error(", self.source)
        self.assertNotIn("st.info(", self.source)
        self.assertNotIn("st.success(", self.source)
        self.assertNotIn("st.warning(", self.source)
        self.assertNotIn("st.error(", self.source)


if __name__ == "__main__":
    unittest.main()
