"""Nudge running GTK applications to re-read the user stylesheet.

GTK reads ~/.config/gtk-4.0/gtk.css once at startup and does not watch the
file, so a regenerated stylesheet stays invisible until the app restarts.
Flipping a setting that GTK listens to makes every running app reload its
theme provider, and therefore re-read gtk.css.

High contrast is used because it is the key the original extension pulsed and
because it leaves color-scheme alone -- tint extensions react to that one.
Measured on a live sandboxed GTK4 app (2026-12-24): one pulse makes it
re-parse the stylesheet, so this reaches Flatpak apps too.

Python 3 stdlib only: gsettings is a plain CLI, no GNOME bindings needed.
"""

import subprocess
import time

KEY = "org.gnome.desktop.a11y.interface"
NAME = "high-contrast"
# GTK coalesces a flip and its revert inside one loop, so the two writes are
# separated by a real pause instead.
HOLD = 200


def _gsettings(args):
    result = subprocess.run(
        ["gsettings", *args], capture_output=True, text=True, check=True
    )
    return result.stdout.strip()


def _sleep(milliseconds):
    time.sleep(milliseconds / 1000)


def refresh(key=KEY, name=NAME, hold=HOLD, run=None, wait=None, log=print):
    """Flip the setting away and back.

    Returns the value it found, which is also the value left behind. Never
    changes the setting permanently.
    """
    run = run or _gsettings
    wait = wait or _sleep
    try:
        original = run(["get", key, name])
    except Exception as error:
        raise RuntimeError(f"GTK refresh needs the gsettings command on PATH. {error}") from error
    if original not in ("true", "false"):
        raise RuntimeError(f"Unexpected value for {key} {name}: {original}")
    flipped = "false" if original == "true" else "true"
    try:
        run(["set", key, name, flipped])
        wait(hold)
    finally:
        try:
            run(["set", key, name, original])
        except Exception as error:
            raise RuntimeError(
                f"Could not restore {name} — set it back in Settings → Accessibility. {error}"
            ) from error
    log(f"refresh: pulsed {name} {original} → {flipped} → {original}; running apps re-read the stylesheet")
    return {"original": original, "key": key, "name": name, "hold": hold}
