import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from install import MARKER, set_import  # noqa: E402


class SetImportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.gtk_css = str(Path(self.tmp.name) / "gtk.css")
        self.stylesheet = str(Path(self.tmp.name) / "iridescence-transparency.css")

    def tearDown(self):
        self.tmp.cleanup()

    def read(self):
        return Path(self.gtk_css).read_text(encoding="utf-8")

    def enable(self, text):
        Path(self.gtk_css).write_text(text, encoding="utf-8")
        set_import(True, gtk_css=self.gtk_css, stylesheet=self.stylesheet)

    def test_is_inserted_after_the_last_import_so_our_alpha_wins(self):
        self.enable('@import url("custom-accent.css");\n\n/* tail */\n')
        text = self.read()
        self.assertLess(text.index("custom-accent.css"), text.index(MARKER))
        self.assertTrue(text.startswith(
            '@import url("custom-accent.css");\n'
            '@import url("iridescence-transparency.css"); /* iridescence-transparency */'
        ))

    def test_appends_when_there_is_no_import_to_follow(self):
        self.enable("/* nothing here */\n")
        self.assertIn('@import url("iridescence-transparency.css");', self.read())

    def test_creates_gtk_css_when_it_does_not_exist(self):
        set_import(True, gtk_css=self.gtk_css, stylesheet=self.stylesheet)
        self.assertIn(MARKER, self.read())

    def test_is_idempotent(self):
        self.enable('@import url("custom-accent.css");\n')
        once = self.read()
        set_import(True, gtk_css=self.gtk_css, stylesheet=self.stylesheet)
        self.assertEqual(self.read(), once)

    def test_removal_leaves_the_rest_intact(self):
        self.enable('@import url("custom-accent.css");\n')
        set_import(False, gtk_css=self.gtk_css, stylesheet=self.stylesheet)
        self.assertEqual(self.read(), '@import url("custom-accent.css");\n')

    def test_refuses_a_user_managed_symlink(self):
        real = Path(self.tmp.name) / "real.css"
        real.write_text("", encoding="utf-8")
        os.symlink(real, self.gtk_css)
        with self.assertRaises(RuntimeError):
            set_import(True, gtk_css=self.gtk_css, stylesheet=self.stylesheet)


if __name__ == "__main__":
    unittest.main()
