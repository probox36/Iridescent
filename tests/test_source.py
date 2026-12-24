import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from install import HEADER  # noqa: E402
from source import extract_managed, read_with_imports, resolve_palette  # noqa: E402

TINTED = """
/* ChromaLeon-like header comment */
@media (prefers-color-scheme: light) {
    @define-color window_bg_color mix(#fafafb, @accent_bg_color, 0.12);
    @define-color card_bg_color mix(#ffffff, @accent_bg_color, 0.06);
}
@media (prefers-color-scheme: dark) {
    @define-color window_bg_color mix(#222226, @accent_bg_color, 0.10);
}
"""

GENERATED_LOOKALIKE = f"""{HEADER}@define-color iridescence_solid_window_bg_color alpha(#fafafb, 0.7);
@define-color window_bg_color alpha(#fafafb, 0.7);
popover {{ --window-bg-color: @iridescence_solid_window_bg_color; }}
"""


def fixture(files):
    tmp = tempfile.TemporaryDirectory()
    for name, content in files.items():
        (Path(tmp.name) / name).write_text(content, encoding="utf-8")
    return tmp


class ReadWithImportsTest(unittest.TestCase):
    def test_inlines_relative_import_chains(self):
        with fixture({
            "gtk.css": '\n\n/* CustomAccentExtension Start */\n@import url("custom-accent.css");\n'
                       '/* CustomAccentExtension End */\n',
            "custom-accent.css": TINTED,
        }) as tmp:
            text = read_with_imports(str(Path(tmp) / "gtk.css"))
        self.assertIn("mix(#fafafb, @accent_bg_color, 0.12)", text)
        self.assertIn("mix(#222226, @accent_bg_color, 0.10)", text)

    def test_skips_the_generated_stylesheet(self):
        with fixture({"iridescence-transparency.css": GENERATED_LOOKALIKE}) as tmp:
            self.assertEqual(read_with_imports(str(Path(tmp) / "iridescence-transparency.css")), "")


class ExtractManagedTest(unittest.TestCase):
    def test_separates_light_and_dark_and_takes_the_last_definition(self):
        found = extract_managed("""
            @media (prefers-color-scheme: light) {
                @define-color window_bg_color #aaa;
                @define-color window_bg_color #bbb;
            }
            @media (prefers-color-scheme: dark) { @define-color window_bg_color #111; }
        """)
        self.assertEqual(found["light|window_bg_color"], "#bbb")
        self.assertEqual(found["dark|window_bg_color"], "#111")

    def test_reads_the_custom_property_form(self):
        found = extract_managed(":root { --secondary-sidebar-bg-color: #123456; }")
        self.assertEqual(found["|secondary_sidebar_bg_color"], "#123456")


class ResolvePaletteTest(unittest.TestCase):
    def test_user_palette_wins_and_the_bundled_one_fills_the_rest(self):
        with fixture({
            "gtk.css": '@import url("custom-accent.css");',
            "custom-accent.css": TINTED,
        }) as tmp:
            result = resolve_palette(entry=str(Path(tmp) / "gtk.css"))
        self.assertTrue(result.found)
        self.assertIn("@define-color window_bg_color mix(#fafafb, @accent_bg_color, 0.12);", result.palette)
        self.assertIn("@define-color sidebar_bg_color #ebebed;", result.palette)

    def test_falls_back_to_the_bundled_palette_when_the_entry_is_missing(self):
        result = resolve_palette(entry="/nonexistent/gtk.css")
        self.assertFalse(result.found)
        self.assertIn("@define-color window_bg_color #fafafb;", result.palette)

    def test_ignores_its_own_output_so_apply_cannot_compound_alpha(self):
        with fixture({
            "gtk.css": '@import url("custom-accent.css");\n@import url("iridescence-transparency.css");\n',
            "custom-accent.css": TINTED,
            "iridescence-transparency.css": GENERATED_LOOKALIKE,
        }) as tmp:
            result = resolve_palette(entry=str(Path(tmp) / "gtk.css"))
        self.assertIn("@define-color window_bg_color mix(#fafafb, @accent_bg_color, 0.12);", result.palette)
        self.assertNotIn("alpha(", result.palette)
        self.assertNotIn("iridescence_solid", result.palette)


if __name__ == "__main__":
    unittest.main()
