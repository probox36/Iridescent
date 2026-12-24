import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
BIN = HERE.parent / "bin" / "iridescence-transparency"


class ApplyEndToEndTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        home = Path(self.tmp.name)
        self.config = home / "config"
        self.data = home / "data"
        (self.data / "flatpak").mkdir(parents=True)  # make flatpak look installed
        (self.config / "gtk-4.0").mkdir(parents=True)
        (self.config / "gtk-4.0" / "custom-accent.css").write_text(
            "@media (prefers-color-scheme: dark) { "
            "@define-color window_bg_color mix(#222226, @accent_bg_color, 0.1); }\n",
            encoding="utf-8",
        )
        (self.config / "gtk-4.0" / "gtk.css").write_text(
            '@import url("custom-accent.css");\n', encoding="utf-8"
        )
        (self.config / "iridescence-transparency").mkdir(parents=True)
        (self.config / "iridescence-transparency" / "config.json").write_text(
            '{"transparency": 40}', encoding="utf-8"
        )
        self.env = {
            **os.environ,
            "HOME": str(home),
            "XDG_CONFIG_HOME": str(self.config),
            "XDG_DATA_HOME": str(self.data),
        }

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(BIN), *args], env=self.env, capture_output=True, text=True, check=True
        ).stdout

    def read(self, *parts):
        return self.config.joinpath(*parts).read_text(encoding="utf-8")

    def override(self):
        return (self.data / "flatpak" / "overrides" / "global").read_text(encoding="utf-8")

    def test_apply_writes_a_translucent_stylesheet_carrying_the_user_tint(self):
        self.run_cli("apply")
        css = self.read("gtk-4.0", "iridescence-transparency.css")
        self.assertIn("alpha(mix(#222226, @accent_bg_color, 0.1), 0.6)", css)
        gtk = self.read("gtk-4.0", "gtk.css")
        self.assertLess(gtk.index("custom-accent.css"), gtk.index("iridescence-transparency.css"))
        self.assertIn("xdg-config/gtk-4.0:ro", self.override())

    def test_apply_is_idempotent(self):
        self.run_cli("apply")
        once = self.read("gtk-4.0", "iridescence-transparency.css")
        self.run_cli("apply")
        self.assertEqual(self.read("gtk-4.0", "iridescence-transparency.css"), once)
        self.assertNotIn("alpha(alpha(", once)

    def test_disable_removes_the_import_and_the_grant_but_keeps_the_user_import(self):
        self.run_cli("apply")
        self.run_cli("disable")
        gtk = self.read("gtk-4.0", "gtk.css")
        self.assertNotIn("iridescence-transparency.css", gtk)
        self.assertIn("custom-accent.css", gtk)
        self.assertNotIn("gtk-4.0:ro", self.override())

    def test_set_writes_the_config_without_rendering(self):
        self.run_cli("set", "transparency", "25")
        self.assertIn('"transparency": 25', self.read("iridescence-transparency", "config.json"))

    def test_status_reports_the_configured_level(self):
        out = self.run_cli("status")
        self.assertIn("transparency: 40%", out)

    def test_rejects_an_unknown_command(self):
        result = subprocess.run(
            [sys.executable, str(BIN), "nope"], env=self.env, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("Unknown command", result.stderr)


if __name__ == "__main__":
    unittest.main()
