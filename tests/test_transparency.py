import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from transparency import OPACITY, make_transparent_styles  # noqa: E402

SOURCE = """
@define-color window_bg_color #fafafb;
@define-color sidebar_bg_color #ebebed;
@define-color view_bg_color #ffffff;
@define-color card_bg_color rgba(255, 255, 255, 0.08);
@define-color accent_bg_color #c75c78;
"""


class MakeTransparentStylesTest(unittest.TestCase):
    def setUp(self):
        self.out = make_transparent_styles(SOURCE, 65)

    def test_window_gets_the_requested_alpha_and_keeps_a_solid_copy(self):
        self.assertIn("@define-color iridescence_solid_window_bg_color #fafafb;", self.out)
        self.assertIn("@define-color window_bg_color alpha(#fafafb, 0.65);", self.out)

    def test_sidebar_and_other_surfaces_use_their_own_factors(self):
        self.assertIn("@define-color sidebar_bg_color alpha(#ebebed, 0.35);", self.out)
        self.assertIn("@define-color view_bg_color alpha(#ffffff, 0.1);", self.out)

    def test_card_stays_opaque_and_is_composited_over_the_solid_window(self):
        self.assertIn("@define-color card_bg_color rgba(255, 255, 255, 0.08);", self.out)
        self.assertIn(
            "@define-color iridescence_solid_card_bg_color "
            "mix(@iridescence_solid_window_bg_color, rgb(255, 255, 255), 0.08);",
            self.out,
        )

    def test_unmanaged_colors_are_left_alone(self):
        self.assertIn("@define-color accent_bg_color #c75c78;", self.out)
        self.assertNotIn("alpha(#c75c78", self.out)

    def test_reinjects_the_solid_fills_for_readability(self):
        self.assertIn("--window-bg-color: @iridescence_solid_window_bg_color;", self.out)
        self.assertIn(":root { --card-bg-color: @iridescence_solid_card_bg_color; }", self.out)
        self.assertIn(
            "window.view { background-color: alpha(@iridescence_solid_view_bg_color, 0.65); }", self.out
        )

    def test_none_keeps_the_source_untouched(self):
        self.assertEqual(make_transparent_styles(SOURCE, OPACITY["opaque"]), SOURCE)

    def test_alpha_is_printed_the_way_js_does(self):
        self.assertIn("alpha(#fafafb, 0.7);", make_transparent_styles(SOURCE, 70))
        self.assertIn("alpha(#fafafb, 1);", make_transparent_styles(SOURCE, 100))

    def test_accepts_the_whole_zero_to_hundred_range(self):
        for opacity in (0, 30, 65, 100):
            self.assertIn("window_bg_color", make_transparent_styles(SOURCE, opacity))

    def test_rejects_an_unknown_opacity(self):
        with self.assertRaises(ValueError):
            make_transparent_styles(SOURCE, 150)
        with self.assertRaises(ValueError):
            make_transparent_styles(SOURCE, 1.5)
        with self.assertRaises(ValueError):
            make_transparent_styles(SOURCE, True)


if __name__ == "__main__":
    unittest.main()
