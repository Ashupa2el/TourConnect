import unittest

from src.ui_design import PAGE_THEMES, contrast_ratio, page_css, page_theme


class PageThemeTests(unittest.TestCase):
    def test_all_application_pages_have_a_theme(self):
        self.assertEqual(len(PAGE_THEMES), 8)
        for page in PAGE_THEMES:
            self.assertIn("accent", page_theme(page))
            self.assertIn("hero_a", page_theme(page))

    def test_pages_share_a_readable_canvas(self):
        backgrounds = {(theme["bg_a"], theme["bg_b"]) for theme in PAGE_THEMES.values()}
        self.assertEqual(len(backgrounds), 1)
        self.assertEqual(next(iter(backgrounds))[0], "#F0E9DC")

    def test_pages_have_distinct_vibrant_accents(self):
        accents = {theme["accent"] for theme in PAGE_THEMES.values()}
        self.assertEqual(len(accents), len(PAGE_THEMES))

    def test_navigation_has_left_sidebar_button_styles_not_radio_pills(self):
        css = page_css(page_theme("Explore India"))
        self.assertIn('[data-testid="stSidebar"]', css)
        self.assertIn("st-key-navigation_", css)
        self.assertIn("sidebar-brand", css)
        self.assertNotIn("stPills", css)

    def test_theme_toggle_is_round_and_icon_only(self):
        css = page_css(page_theme("Explore India"))
        self.assertIn(".st-key-ite_toggle_appearance button", css)
        self.assertIn("border-radius:50% !important", css)
        self.assertIn("width:2.8rem !important", css)

    def test_navigation_selected_state_forces_white_text_on_deep_emerald(self):
        css = page_css(page_theme("AI Discover"))
        self.assertIn('background:#075B4F !important', css)
        self.assertIn('color:#FFFFFF !important', css)
        self.assertIn('data-testid="stBaseButton-primary"', css)
        self.assertGreaterEqual(contrast_ratio("#FFFFFF", "#075B4F"), 7.0)

    def test_sidebar_navigation_uses_a_fixed_icon_column_and_left_aligned_labels(self):
        css = page_css(page_theme("Explore India"))
        self.assertIn('button > div', css)
        self.assertIn('justify-content:flex-start !important', css)
        self.assertIn('button [data-testid="stMarkdownContainer"] p', css)
        self.assertIn('button [data-testid="stIconMaterial"] + *', css)
        self.assertIn('text-align:left !important', css)
        self.assertIn('flex:0 0 1.45rem !important', css)

    def test_sidebar_icons_are_filled_high_contrast_material_symbols(self):
        css = page_css(page_theme("Explore India"))
        self.assertIn("font-variation-settings:'FILL' 1,'wght' 650,'GRAD' 0,'opsz' 24", css)
        self.assertIn('font-size:1.32rem !important', css)
        self.assertIn('opacity:1 !important', css)

    def test_editorial_masthead_has_no_large_card_or_gradient_treatment(self):
        css = page_css(page_theme("Explore India"))
        self.assertIn('.site-masthead', css)
        self.assertIn('background:transparent !important', css)
        self.assertIn('box-shadow:none !important', css)
        self.assertIn('.site-masthead__side-note', css)

    def test_theme_toggle_is_centered_in_its_slot_and_icon(self):
        css = page_css(page_theme("Explore India"))
        self.assertIn('align-items:center !important', css)
        self.assertIn('justify-content:center !important', css)
        self.assertIn('margin:0 auto !important', css)
        self.assertIn('width:46px !important', css)
        self.assertIn('height:46px !important', css)

    def test_alert_text_uses_high_contrast_light_surface(self):
        css = page_css(page_theme("Hotels & Stays"))
        self.assertIn("background:#EAF3EF", css)
        self.assertIn("color:#173C35", css)
        self.assertGreaterEqual(contrast_ratio("#173C35", "#EAF3EF"), 7.0)

    def test_app_owned_status_notices_have_explicit_light_backgrounds_and_contrast(self):
        css = page_css(page_theme("Explore India"))
        self.assertIn(".ite-notice--info", css)
        self.assertIn(".ite-notice--success", css)
        self.assertIn(".ite-notice--warning", css)
        self.assertIn(".ite-notice--error", css)
        self.assertGreaterEqual(contrast_ratio("#183F57", "#EAF2F8"), 4.5)
        self.assertGreaterEqual(contrast_ratio("#174B2C", "#E9F4EB"), 4.5)
        self.assertIn('[data-testid*="stAlert"]', css)
        self.assertIn('[class*="stAlert"]', css)

    def test_regular_text_and_link_accent_meet_wcag_aa(self):
        for page, theme in PAGE_THEMES.items():
            with self.subTest(page=page):
                self.assertGreaterEqual(contrast_ratio(theme["ink"], theme["surface"]), 4.5)
                self.assertGreaterEqual(contrast_ratio(theme["muted"], theme["bg_b"]), 4.5)
                self.assertGreaterEqual(contrast_ratio(theme["accent"], theme["surface"]), 4.5)

    def test_fullscreen_image_viewer_is_contain_fit_and_bounded(self):
        css = page_css(page_theme("Explore India"))
        self.assertIn(".ite-lightbox", css)
        self.assertIn("object-fit:contain", css)
        self.assertIn("max-height:100%", css)
        self.assertIn("height:min(72vh,760px)", css)

    def test_native_fullscreen_photo_does_not_inherit_thumbnail_crop_dimensions(self):
        css = page_css(page_theme("Explore India"))
        self.assertIn("aspect-ratio:3 / 2", css)
        self.assertIn('[data-testid="stImageFullscreen"] img', css)
        self.assertIn('[data-testid="stImageViewer"] img', css)
        self.assertIn('[aria-modal="true"] img', css)
        self.assertIn("max-width:94vw", css)
        self.assertIn("max-height:88vh", css)
        self.assertIn("object-fit:contain !important", css)
        self.assertNotIn("height:340px !important", css)
        self.assertNotIn("height:205px !important", css)
        self.assertNotIn("height:142px !important", css)

    def test_shared_canvas_has_sufficient_contrast_tokens(self):
        for theme in PAGE_THEMES.values():
            self.assertEqual(theme["ink"], "#153C35")
            self.assertEqual(theme["surface"], "#FFFEFA")


    def test_dark_mode_has_dark_canvas_surfaces_and_readable_text(self):
        css = page_css(page_theme("Explore India"), "Dark")
        self.assertIn("color-scheme: dark", css)
        self.assertIn("--ite-canvas: #1B2521", css)
        self.assertIn("background:#2C3A34", css)
        self.assertIn("color:#EAF0EC", css)
        self.assertNotIn("@media (prefers-color-scheme: dark)", css)
        self.assertGreaterEqual(contrast_ratio("#EAF0EC", "#2C3A34"), 7.0)
        self.assertGreaterEqual(contrast_ratio("#BECCC3", "#1B2521"), 7.0)

    def test_system_mode_uses_os_preference_to_switch_dark_overrides(self):
        css = page_css(page_theme("Explore India"), "System")
        self.assertIn("color-scheme: light", css)
        self.assertIn("@media (prefers-color-scheme: dark)", css)
        self.assertIn("color-scheme: dark", css)
        self.assertIn("--ite-canvas: #1B2521", css)

    def test_light_mode_stays_light_and_does_not_apply_dark_overrides(self):
        css = page_css(page_theme("Explore India"), "Light")
        self.assertIn("color-scheme: light", css)
        self.assertNotIn("--ite-canvas: #101A18", css)
        self.assertNotIn("@media (prefers-color-scheme: dark)", css)

    def test_unknown_page_uses_safe_default(self):
        self.assertEqual(page_theme("unknown"), page_theme("Explore India"))


    def test_custom_hero_and_destination_paragraphs_override_webkit_text_fill(self):
        css = page_css(page_theme("AI Discover"))
        self.assertIn("-webkit-text-fill-color:rgba(255,252,244,.94) !important", css)
        self.assertIn("-webkit-text-fill-color:rgba(255,255,255,.93) !important", css)
        self.assertIn("-webkit-text-fill-color:rgba(255,255,255,.94) !important", css)


    def test_dark_mode_uses_soft_layered_forest_surfaces_not_near_black_cards(self):
        css = page_css(page_theme("Explore India"), "Dark")
        self.assertIn("--ite-canvas: #1B2521", css)
        self.assertIn("--ite-surface: #2C3A34", css)
        self.assertIn("background:#35473F !important", css)
        dark_section = css[css.rfind(":root {"): ]
        self.assertNotIn("background:#FFFEFA !important", dark_section)
        self.assertGreaterEqual(contrast_ratio("#EAF0EC", "#2C3A34"), 7.0)
        self.assertGreaterEqual(contrast_ratio("#BECCC3", "#1B2521"), 7.0)

    def test_dark_mode_styles_enabled_and_disabled_buttons_with_soft_surfaces(self):
        css = page_css(page_theme("AI Discover"), "Dark")
        self.assertIn("button:disabled", css)
        self.assertIn("button[aria-disabled=\"true\"]", css)
        self.assertIn("background:#35473F !important", css)
        self.assertIn("background:#2B3933 !important", css)
        self.assertIn("-webkit-text-fill-color:#B8C8BE !important", css)

    def test_dark_mode_covers_baseweb_selects_and_number_input_controls(self):
        css = page_css(page_theme("AI Discover"), "Dark")
        self.assertIn('div[data-baseweb="select"] [role="combobox"]', css)
        self.assertIn('[data-testid="stNumberInput"] button', css)
        self.assertIn('div[data-baseweb="input"] > div', css)
        self.assertIn("background:#35473F !important", css)



if __name__ == "__main__":
    unittest.main()
