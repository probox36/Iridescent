"""Core commands. Each is a plain function so the future GUI can call the same
logic by spawning the CLI (the core stays the single source of truth).

Python 3 stdlib only.
"""

import os

from config import config_path, load_config, save_config
from flatpak import GRANT, flatpak_available, flatpak_paths, set_flatpak_access
from install import HEADER, clear_stylesheet, gtk_css_path, set_import, stylesheet_path, write_stylesheet
from refresh import refresh  # noqa: F401  (re-exported as the `refresh` command)
from source import default_entry, resolve_palette
from transparency import make_transparent_styles


def flatpak_step(enabled, log):
    paths = flatpak_paths()
    if not flatpak_available() and not os.path.exists(paths["override"]):
        log("flatpak: not installed; skipped")
        return
    try:
        set_flatpak_access(enabled, paths["override"], paths["state"])
        log(f"flatpak: {'granted ' + GRANT if enabled else 'permissions removed'}")
    except Exception as error:
        log(f"flatpak: {error}")


def apply(log=print):
    config = load_config()
    palette, found = resolve_palette()
    opacity = 100 - config["transparency"]
    write_stylesheet(HEADER + make_transparent_styles(palette, opacity))
    set_import(True)
    log(f"transparency: {config['transparency']}%  →  {stylesheet_path()}")
    log(f"palette:      {'user tint (injected via gtk.css)' if found else 'bundled fallback'}")
    flatpak_step(True, log)
    return config


def disable(log=print):
    clear_stylesheet()
    set_import(False)
    log(f"disabled: import removed from {gtk_css_path()}")
    flatpak_step(False, log)


def set_values(values, log=print):
    if "transparency" not in values:
        raise ValueError("Usage: set transparency <0-100>")
    config = {**load_config(), **values}
    save_config(config)
    log(f"transparency = {config['transparency']}%  (run \"apply\" to take effect)")
    return config


def status(log=print):
    config = load_config()
    installed = os.path.exists(stylesheet_path())
    log(f"config:       {config_path()}")
    log(f"transparency: {config['transparency']}%")
    log(f"installed:    {stylesheet_path() if installed else 'no'}")
    log(f"flatpak:      {'available' if flatpak_available() else 'not installed'}")
    log(f"source:       {default_entry()}")
