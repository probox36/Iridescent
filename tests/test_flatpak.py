import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flatpak import GRANT, read_entries, set_flatpak_access  # noqa: E402


class SetFlatpakAccessTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.override = str(Path(self.tmp.name) / "overrides" / "global")
        self.state = str(Path(self.tmp.name) / "state.json")

    def tearDown(self):
        self.tmp.cleanup()

    def write_override(self, text):
        Path(self.override).parent.mkdir(parents=True, exist_ok=True)
        Path(self.override).write_text(text, encoding="utf-8")

    def entries(self):
        return read_entries(Path(self.override).read_text(encoding="utf-8"))

    def test_enable_adds_the_grant_and_records_ownership(self):
        set_flatpak_access(True, self.override, self.state)
        self.assertEqual(self.entries(), [GRANT])
        self.assertEqual(json.loads(Path(self.state).read_text())["added"], [GRANT])

    def test_enable_merges_with_existing_entries(self):
        self.write_override("[Context]\nfilesystems=xdg-config/gtk-3.0:ro;\n")
        set_flatpak_access(True, self.override, self.state)
        self.assertEqual(self.entries(), ["xdg-config/gtk-3.0:ro", GRANT])

    def test_disable_removes_only_what_we_added(self):
        self.write_override("[Context]\nfilesystems=xdg-config/gtk-3.0:ro;\n")
        set_flatpak_access(True, self.override, self.state)
        set_flatpak_access(False, self.override, self.state)
        self.assertEqual(self.entries(), ["xdg-config/gtk-3.0:ro"])

    def test_refuses_when_the_path_is_explicitly_blocked(self):
        self.write_override("[Context]\nfilesystems=!xdg-config/gtk-4.0;\n")
        with self.assertRaises(RuntimeError):
            set_flatpak_access(True, self.override, self.state)

    def test_disable_without_a_record_does_nothing(self):
        set_flatpak_access(False, self.override, self.state)
        self.assertFalse(Path(self.override).exists())


if __name__ == "__main__":
    unittest.main()
