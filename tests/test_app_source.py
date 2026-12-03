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

    def test_main_navigation_is_pinned_in_the_left_sidebar(self):
        self.assertIn('with st.sidebar:', self.source)
        self.assertIn('key=f"navigation_{page_index}"', self.source)
        self.assertIn('icon=f":material/{PAGE_ICONS[page]}:"', self.source)
        self.assertIn('type="primary" if page == active_page else "secondary"', self.source)
        self.assertNotIn('st.container(key="site-navigation")', self.source)
        self.assertNotIn("st.pills(", self.source)
        self.assertNotIn("st.radio(", self.source)

    def test_header_exposes_single_circular_light_dark_theme_toggle(self):
        self.assertIn('key="ite_toggle_appearance"', self.source)
        self.assertIn('icon=theme_icon', self.source)
        self.assertIn('def toggle_appearance()', self.source)
        self.assertIn('page_css(page_palette, appearance_mode)', self.source)
        self.assertNotIn('st.segmented_control(', self.source)

    def test_navigation_labels_are_plain_text_with_material_icons(self):
        page_options = self.source.split('PAGE_OPTIONS = [', 1)[1].split(']', 1)[0]
        self.assertIn('"Explore India"', page_options)
        self.assertNotIn('🌏', page_options)
        self.assertNotIn('📍', page_options)
        self.assertNotIn('✨', page_options)

    def test_header_uses_editorial_masthead_instead_of_generic_brand_card(self):
        self.assertIn('class="site-masthead"', self.source)
        self.assertIn('site-masthead__eyebrow', self.source)
        self.assertIn('site-masthead__title', self.source)
        self.assertIn("class=\'site-status-line\'", self.source)
        self.assertNotIn('<div class="brandbar">', self.source)
        self.assertNotIn('DISCOVER · PLAN · EXPERIENCE</div></div>', self.source)

    def test_sidebar_material_icon_set_is_consistent_and_explicitly_left_positioned(self):
        expected_icons = {
            '"Explore India": "travel_explore"',
            '"Destination Guide": "map"',
            '"AI Discover": "manage_search"',
            '"Plan My Trip": "route"',
            '"Hotels & Stays": "hotel"',
            '"Travel Services": "directions_bus"',
            '"My Wishlist": "bookmark"',
            '"About": "info"',
        }
        for icon_mapping in expected_icons:
            with self.subTest(icon_mapping=icon_mapping):
                self.assertIn(icon_mapping, self.source)
        self.assertIn('icon_position="left"', self.source)

    def test_theme_toggle_is_centered_inside_its_header_slot(self):
        self.assertIn('header_brand, header_theme = st.columns([12.0, 0.75]', self.source)
        self.assertIn('key="ite_toggle_appearance"', self.source)
        self.assertIn('icon_position="left"', self.source)

    def test_only_verified_image_bytes_are_sent_to_streamlit(self):
        self.assertIn("st.image(image_bytes, width=width, alt=alt)", self.source)
        self.assertNotIn('st.image(photo["image_url"]', self.source)
        self.assertNotIn('st.image(rec_photo["image_url"]', self.source)
        self.assertNotIn('st.image(saved_photo["image_url"]', self.source)

    def test_recommendations_render_subject_matched_photo_galleries(self):
        self.assertIn("get_cached_commons_photo_galleries(rec_photo_queries, max_photos=3)", self.source)
        self.assertIn("render_commons_photo_gallery(", self.source)
        self.assertIn("globally_seen_photo_urls", self.source)

    def test_single_photo_uses_streamlit_native_fullscreen_control(self):
        self.assertIn('st.image(image_bytes, width=width, alt=alt)', self.source)
        self.assertNotIn('View full photo', self.source)
        ui_css = (Path(__file__).resolve().parents[1] / "src" / "ui_design.py").read_text(encoding="utf-8")
        self.assertIn("native image toolbar visible", ui_css)
        self.assertNotIn('[data-testid="stElementToolbar"] {{ display:none', ui_css)

    def test_multi_photo_gallery_dialog_preserves_contain_fit_navigation(self):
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

    def test_destination_guide_actions_have_a_visible_gap_below_the_hero_card(self):
        guide_start = self.source.index('# ----------------------------- DESTINATION GUIDE -----------------------------')
        guide_end = self.source.index('# -----------------------------', guide_start + 20)
        guide = self.source[guide_start:guide_end]
        panel = guide.index("class='guide-copy-panel'")
        spacer = guide.index("guide-action-spacer")
        action = guide.index('st.button("Discover attractions"')
        self.assertLess(panel, spacer)
        self.assertLess(spacer, action)
        ui_css = (Path(__file__).resolve().parents[1] / "src" / "ui_design.py").read_text(encoding="utf-8")
        self.assertIn(".guide-action-spacer", ui_css)
        self.assertIn("height:1rem", ui_css)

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

    def test_user_interface_uses_material_icons_instead_of_emoji_glyphs(self):
        source_files = [
            Path(__file__).resolve().parents[1] / "app.py",
            Path(__file__).resolve().parents[1] / "src" / "destination_catalog.py",
            Path(__file__).resolve().parents[1] / "src" / "live_data.py",
        ]
        emoji_ranges = ((0x1F000, 0x1FAFF), (0x2600, 0x27BF), (0x2300, 0x23FF))
        for path in source_files:
            text = path.read_text(encoding="utf-8")
            pictographs = [
                character for character in text
                if any(start <= ord(character) <= end for start, end in emoji_ranges)
            ]
            self.assertEqual(pictographs, [], f"Emoji glyph remains in {path.name}")


if __name__ == "__main__":
    unittest.main()
