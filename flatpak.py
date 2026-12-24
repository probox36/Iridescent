"""Automatic Flatpak access so sandboxed apps see the host GTK stylesheet.

Adds a read-only grant for xdg-config/gtk-4.0 to the user's global Flatpak
overrides, merging with (never clobbering) existing entries and recording what
it added so it can be undone cleanly. Python 3 stdlib only; no flatpak CLI
required.

Only one grant is needed: the generated stylesheet lives inside gtk-4.0.
"""

import json
import os
import re
from pathlib import Path

GRANT = "xdg-config/gtk-4.0:ro"


def flatpak_paths():
    config = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    data = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return {
        "override": os.path.join(data, "flatpak", "overrides", "global"),
        "state": os.path.join(config, "iridescence-transparency", "flatpak-state.json"),
    }


def flatpak_available():
    data = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    if os.path.exists(os.path.join(data, "flatpak")):
        return True
    return any(
        directory and os.path.exists(os.path.join(directory, "flatpak"))
        for directory in os.environ.get("PATH", "").split(":")
    )


def _path_of(entry):
    return re.sub(r":(?:ro|rw|create)$", "", re.sub(r"^!", "", entry))


def read_entries(text):
    section = None
    for raw in re.split(r"\r?\n", text):
        line = raw.strip()
        if re.match(r"^\[.*\]$", line):
            section = line
            continue
        if section == "[Context]":
            match = re.match(r"^filesystems\s*=\s*(.*)$", line)
            if match:
                return [value.strip() for value in match.group(1).split(";") if value.strip()]
    return []


def write_entries(text, entries):
    eol = "\r\n" if "\r\n" in text else "\n"
    lines = re.split(r"\r?\n", text) if text else []
    value = "".join(f"{entry};" for entry in entries)
    section = None
    context_at = -1
    filesystems_at = -1
    for index, raw in enumerate(lines):
        line = raw.strip()
        if re.match(r"^\[.*\]$", line):
            section = line
            if section == "[Context]":
                context_at = index
            continue
        if section == "[Context]" and filesystems_at == -1 and re.match(r"^filesystems\s*=", line):
            filesystems_at = index
    if filesystems_at != -1:
        if entries:
            lines[filesystems_at] = f"filesystems={value}"
        else:
            del lines[filesystems_at]
    elif entries:
        if context_at != -1:
            lines.insert(context_at + 1, f"filesystems={value}")
        else:
            if lines and lines[-1].strip() != "":
                lines.append("")
            lines.extend(["[Context]", f"filesystems={value}"])
    return eol.join(lines)


def set_flatpak_access(enabled, override_file, state_file):
    current = (
        Path(override_file).read_text(encoding="utf-8", errors="replace")
        if os.path.exists(override_file)
        else ""
    )
    saved = json.loads(Path(state_file).read_text(encoding="utf-8")) if os.path.exists(state_file) else {"added": []}
    added = saved.get("added") if isinstance(saved, dict) else None
    if not isinstance(added, list) or any(entry != GRANT for entry in added):
        raise RuntimeError("Invalid Iridescence Flatpak permission record")
    if not enabled and not added:
        return

    entries = read_entries(current)
    if enabled:
        for entry in entries:
            if _path_of(entry) == _path_of(GRANT) and entry.startswith("!"):
                raise RuntimeError(
                    f"Flatpak access to {_path_of(GRANT)} is explicitly blocked. "
                    "Review that permission first."
                )
        if not any(_path_of(entry) == _path_of(GRANT) for entry in entries):
            entries.append(GRANT)
            if GRANT not in added:
                added.append(GRANT)
        # Save ownership before writing the override, so a failed write stays undoable.
        os.makedirs(os.path.dirname(state_file), exist_ok=True)
        Path(state_file).write_text(json.dumps(saved), encoding="utf-8")
    else:
        entries = [entry for entry in entries if entry not in added]

    next_text = write_entries(current, entries)
    if next_text != current or not os.path.exists(override_file):
        os.makedirs(os.path.dirname(override_file), exist_ok=True)
        Path(override_file).write_text(next_text, encoding="utf-8")
    if not enabled:
        os.makedirs(os.path.dirname(state_file), exist_ok=True)
        Path(state_file).write_text(json.dumps({"added": []}), encoding="utf-8")
