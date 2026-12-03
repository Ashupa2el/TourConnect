from pathlib import Path
import tomllib
import unittest


class StreamlitToolbarConfigTests(unittest.TestCase):
    def test_toolbar_mode_hides_developer_controls(self):
        config_path = Path(__file__).resolve().parents[1] / ".streamlit" / "config.toml"
        self.assertTrue(config_path.is_file(), f"Missing Streamlit config: {config_path}")
        with config_path.open("rb") as config_file:
            config = tomllib.load(config_file)
        self.assertEqual(config.get("client", {}).get("toolbarMode"), "viewer")

    def test_theme_selector_is_owned_by_the_app_header(self):
        config_path = Path(__file__).resolve().parents[1] / ".streamlit" / "config.toml"
        with config_path.open("rb") as config_file:
            config = tomllib.load(config_file)
        theme = config.get("theme", {})
        self.assertEqual(theme.get("base"), "light")
        self.assertNotIn("light", theme)
        self.assertNotIn("dark", theme)
        # A single Streamlit theme hides the duplicate menu theme selector;
        # the app provides its own circular Light / Dark toggle.
        app_source = (Path(__file__).resolve().parents[1] / "app.py").read_text(encoding="utf-8")
        self.assertIn('key="ite_toggle_appearance"', app_source)
        self.assertIn('def toggle_appearance()', app_source)
        self.assertNotIn('st.segmented_control(', app_source)


if __name__ == "__main__":
    unittest.main()
