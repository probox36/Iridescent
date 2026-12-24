"""Configuration for the transparency core: a single JSON file the tool reads.

Python 3 stdlib only: no GNOME, no external deps.
"""

import json
import os
from pathlib import Path

DEFAULTS = {"transparency": 35}


def _is_int(value):
    # bool is an int subclass in Python, but JSON true is not a percentage.
    return isinstance(value, int) and not isinstance(value, bool)


def config_dir():
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return os.path.join(base, "iridescence-transparency")


def config_path():
    return os.path.join(config_dir(), "config.json")


def normalize(config):
    """Validate and normalize a config dict.

    Only ``transparency`` (percent, 0-100) exists for now; anything else is
    ignored.
    """
    value = None if not config else config.get("transparency")
    transparency = DEFAULTS["transparency"] if value is None else value
    if not _is_int(transparency) or not 0 <= transparency <= 100:
        raise ValueError(
            f"transparency must be an integer between 0 and 100, got {json.dumps(transparency)}"
        )
    return {"transparency": transparency}


def load_config(file=None):
    file = file or config_path()
    if not os.path.exists(file):
        return dict(DEFAULTS)
    return normalize(json.loads(Path(file).read_text(encoding="utf-8")))


def save_config(config, file=None):
    file = file or config_path()
    os.makedirs(os.path.dirname(file), exist_ok=True)
    Path(file).write_text(json.dumps(normalize(config), indent=2) + "\n", encoding="utf-8")
