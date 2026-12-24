"""Resolves the effective surface palette from the user's GTK4 stylesheet.

Instead of reading one hardcoded file (e.g. ChromaLeon's custom-accent.css),
it reads what GTK actually loads -- ~/.config/gtk-4.0/gtk.css -- follows its
@import chain in cascade order, and takes the last definition of each surface.
That works with any extension that injects tint via the user gtk.css.

Python 3 stdlib only: no GNOME Shell, no GJS.
"""

import os
import re
from collections import namedtuple
from pathlib import Path
from urllib.parse import unquote, urlparse

from install import GENERATED
from surfaces import MANAGED, is_managed

HERE = Path(__file__).resolve().parent
_IMPORT = re.compile(r"""@import\s+(?:url\(\s*)?(["']?)([^"'()\s]+)\1\s*\)?\s*;""")

Palette = namedtuple("Palette", ["palette", "found"])


def default_entry():
    config = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return os.path.join(config, "gtk-4.0", "gtk.css")


def _import_target(resolved, target):
    if target.startswith("file://"):
        return unquote(urlparse(target).path)
    return os.path.join(os.path.dirname(resolved), target)


def read_with_imports(file_path, seen=None):
    """Read a stylesheet and inline its @import chain, preserving cascade order.

    Paths are resolved relative to the importing file; file:// URIs are accepted.
    Our own generated stylesheet is skipped: it sits in the same chain, so reading
    it back would wrap another alpha() around the previous run's result.
    """
    seen = set() if seen is None else seen
    resolved = os.path.abspath(file_path)
    if resolved in seen:
        return ""
    seen.add(resolved)
    try:
        text = Path(resolved).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    if GENERATED in text:
        return ""
    return _IMPORT.sub(lambda match: read_with_imports(_import_target(resolved, match.group(2)), seen), text)


def _media_key(prelude):
    if re.search(r"prefers-color-scheme\s*:\s*dark", prelude, re.IGNORECASE):
        return "dark"
    if re.search(r"prefers-color-scheme\s*:\s*light", prelude, re.IGNORECASE):
        return "light"
    return re.sub(r"\s+", " ", prelude).strip()


def extract_managed(css):
    """Extract managed surface definitions, keyed by "context|name".

    Context is the enclosing prefers-color-scheme, or "". Last definition wins.
    """
    clean = re.sub(r"/\*[\s\S]*?\*/", "", css)
    found = {}
    stack = []
    buffer = ""

    def context():
        for prelude in reversed(stack):
            if re.match(r"^\s*@media", prelude):
                return _media_key(prelude)
        return ""

    def handle(text):
        statement = text.strip()
        if not statement:
            return
        define = re.match(r"^@define-color\s+([\w-]+)\s+([\s\S]+)$", statement)
        custom = re.match(r"^--([\w-]+)\s*:\s*([\s\S]+)$", statement)
        if define:
            name, value = define.group(1), define.group(2)
        elif custom:
            name, value = custom.group(1).replace("-", "_"), custom.group(2)
        else:
            return
        if is_managed(name):
            found[f"{context()}|{name}"] = value.strip()

    for char in clean:
        if char == "{":
            stack.append(buffer)
            buffer = ""
        elif char == "}":
            handle(buffer)
            buffer = ""
            if stack:
                stack.pop()
        elif char == ";":
            handle(buffer)
            buffer = ""
        else:
            buffer += char
    handle(buffer)
    return found


def _emit_palette(found):
    by_context = {}
    for key, value in found.items():
        context, _, name = key.partition("|")
        by_context.setdefault(context, {})[name] = value
    known = ["", "light", "dark"]
    contexts = [c for c in known if c in by_context]
    contexts += [c for c in by_context if c not in known]
    out = ""
    for context in contexts:
        defs = [
            f"@define-color {name} {by_context[context][name]};"
            for name in MANAGED
            if name in by_context[context]
        ]
        if not defs:
            continue
        if context == "":
            out += "\n".join(defs) + "\n"
        else:
            out += "@media (prefers-color-scheme: %s) {\n    %s\n}\n" % (context, "\n    ".join(defs))
    return out


def resolve_palette(entry=None, fallback=None):
    """Merge the bundled palette with the effective user palette (user wins).

    Returns a Palette of the emitted CSS and whether the user stylesheet defined
    any managed surface.
    """
    if entry is None:
        entry = default_entry()
    if fallback is None:
        fallback = (HERE / "themes" / "gtk.css").read_text(encoding="utf-8", errors="replace")
    merged = extract_managed(fallback)
    effective = extract_managed(read_with_imports(entry)) if entry else {}
    merged.update(effective)
    return Palette(_emit_palette(merged), len(effective) > 0)
