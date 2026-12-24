"""Filesystem side of the core: where the generated stylesheet lives and how the
@import line in ~/.config/gtk-4.0/gtk.css is managed.

Python 3 stdlib only.
"""

import os
import re
from pathlib import Path

MARKER = "/* iridescence-transparency */"

# First line of the generated stylesheet. The resolver uses it to recognise --
# and skip -- its own output when it shows up in the @import chain.
GENERATED = "Iridescence transparency — generated"
HEADER = f"/* {GENERATED}. Do not edit by hand. */\n"


def config_home():
    return os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")


def gtk_dir():
    return os.path.join(config_home(), "gtk-4.0")


def gtk_css_path():
    return os.path.join(gtk_dir(), "gtk.css")


def stylesheet_path():
    return os.path.join(gtk_dir(), "iridescence-transparency.css")


def write_stylesheet(css, file=None):
    file = file or stylesheet_path()
    os.makedirs(os.path.dirname(file), exist_ok=True)
    Path(file).write_text(css, encoding="utf-8")


def clear_stylesheet(file=None):
    file = file or stylesheet_path()
    if os.path.exists(file):
        Path(file).write_text("/* Iridescence transparency is disabled. */\n", encoding="utf-8")


def set_import(enabled, gtk_css=None, stylesheet=None):
    """Add or remove our single @import line in gtk.css.

    Idempotent; other content is preserved; a user-managed symlink is refused
    rather than clobbered.

    The line is inserted *after* the last existing @import, not at the top: GTK
    resolves @define-color last-wins, so a tint extension imported after us would
    otherwise override the alpha() values we re-declare.
    """
    gtk_css = gtk_css or gtk_css_path()
    stylesheet = stylesheet or stylesheet_path()
    if os.path.exists(gtk_css) and os.path.islink(gtk_css):
        raise RuntimeError("gtk.css is a user-managed symlink. Add the Iridescence import manually.")
    line = f'@import url("{os.path.basename(stylesheet)}"); {MARKER}'
    text = Path(gtk_css).read_text(encoding="utf-8", errors="replace") if os.path.exists(gtk_css) else ""
    bom = "\ufeff" if text.startswith("\ufeff") else ""
    eol = "\r\n" if "\r\n" in text else "\n"
    body = re.sub(rf"^.*{re.escape(MARKER)}.*\r?\n?", "", text[len(bom):], flags=re.MULTILINE)
    if enabled:
        imports = list(re.finditer(r"^[^\S\r\n]*@import\b[^\n]*$", body, flags=re.MULTILINE))
        if imports:
            at = imports[-1].end()
            body = f"{body[:at]}{eol}{line}{body[at:]}"
        elif body == "" or body.endswith("\n"):
            body = f"{body}{line}{eol}"
        else:
            body = f"{body}{eol}{line}{eol}"
    next_text = bom + body
    if next_text != text:
        os.makedirs(os.path.dirname(gtk_css), exist_ok=True)
        Path(gtk_css).write_text(next_text, encoding="utf-8")
