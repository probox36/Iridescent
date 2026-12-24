import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from surfaces import MANAGED, SURFACES, is_managed  # noqa: E402


class SurfacesTest(unittest.TestCase):
    def test_wraps_the_surface_symbols(self):
        for name in (
            "window_bg_color", "view_bg_color", "headerbar_bg_color", "headerbar_backdrop_color",
            "sidebar_bg_color", "sidebar_backdrop_color",
            "secondary_sidebar_bg_color", "secondary_sidebar_backdrop_color",
        ):
            self.assertIsNotNone(SURFACES.match(name), name)

    def test_leaves_card_and_other_colors_alone(self):
        for name in ("card_bg_color", "accent_bg_color", "iridescence_solid_window_bg_color"):
            self.assertIsNone(SURFACES.match(name), name)

    def test_managed_is_a_lookup_not_a_prefix_match(self):
        self.assertEqual(len(MANAGED), 9)
        self.assertTrue(is_managed("card_bg_color"))
        self.assertFalse(is_managed("window_bg"))
        self.assertFalse(is_managed("iridescence_solid_window_bg_color"))


if __name__ == "__main__":
    unittest.main()
