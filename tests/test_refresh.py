import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from refresh import HOLD, KEY, NAME, refresh  # noqa: E402

quiet = lambda *_: None  # noqa: E731


class Recorder:
    def __init__(self, initial):
        self.calls = []
        self.value = initial

    def run(self, args):
        self.calls.append(" ".join(args))
        if args[0] == "set":
            self.value = args[3]
        return self.value


class RefreshTest(unittest.TestCase):
    def test_pulses_high_contrast_away_and_back(self):
        recorder = Recorder("false")
        held = []
        result = refresh(run=recorder.run, wait=held.append, log=quiet)
        self.assertEqual(
            recorder.calls,
            [f"get {KEY} {NAME}", f"set {KEY} {NAME} true", f"set {KEY} {NAME} false"],
        )
        self.assertEqual(held, [HOLD])
        self.assertEqual(recorder.value, "false")
        self.assertEqual(result["original"], "false")

    def test_inverts_from_an_enabled_state(self):
        recorder = Recorder("true")
        refresh(run=recorder.run, wait=quiet, log=quiet)
        self.assertEqual(recorder.calls[1:], [f"set {KEY} {NAME} false", f"set {KEY} {NAME} true"])
        self.assertEqual(recorder.value, "true")

    def test_restores_the_setting_when_the_pulse_write_fails(self):
        recorder = Recorder("false")

        def run(args):
            if args[0] == "set" and args[3] == "true":
                recorder.calls.append(" ".join(args))
                raise RuntimeError("dbus down")
            return recorder.run(args)

        with self.assertRaises(RuntimeError):
            refresh(run=run, wait=quiet, log=quiet)
        self.assertEqual(recorder.value, "false")
        self.assertIn(f"set {KEY} {NAME} false", recorder.calls)

    def test_reports_a_missing_gsettings(self):
        def run(_args):
            raise FileNotFoundError("gsettings")

        with self.assertRaises(RuntimeError) as caught:
            refresh(run=run, wait=quiet, log=quiet)
        self.assertIn("gsettings command on PATH", str(caught.exception))

    def test_refuses_an_unexpected_value(self):
        with self.assertRaises(RuntimeError):
            refresh(run=lambda _args: "maybe", wait=quiet, log=quiet)


if __name__ == "__main__":
    unittest.main()
