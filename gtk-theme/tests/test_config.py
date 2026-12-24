import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import DEFAULTS, load_config, normalize, save_config  # noqa: E402


class ConfigTest(unittest.TestCase):
    def test_defaults_when_the_file_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(load_config(str(Path(tmp) / "nope.json")), DEFAULTS)

    def test_round_trips_a_saved_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = str(Path(tmp) / "config.json")
            save_config({"transparency": 42}, file)
            self.assertEqual(load_config(file), {"transparency": 42})
            self.assertEqual(json.loads(Path(file).read_text()), {"transparency": 42})

    def test_defaults_a_missing_field(self):
        self.assertEqual(normalize({}), DEFAULTS)
        self.assertEqual(normalize(None), DEFAULTS)
        self.assertEqual(normalize({"transparency": None}), DEFAULTS)

    def test_ignores_unknown_keys(self):
        self.assertEqual(normalize({"transparency": 10, "tint": "red"}), {"transparency": 10})

    def test_rejects_out_of_range_or_non_integer_values(self):
        for value in (150, -1, 1.5, "10", True):
            with self.assertRaises(ValueError, msg=repr(value)):
                normalize({"transparency": value})


if __name__ == "__main__":
    unittest.main()
