"""Static GTK4 transparency, extracted from Iridescence (styles.js, transparency step).

Pure CSS generation: no GNOME Shell, no GJS, no runtime.

It only turns the named surface colors into translucent fills and re-injects
the opaque copies where readability needs them. No tint, outlines or shadows.
"""

import re

from surfaces import SURFACES

# None keeps the source untouched (fully opaque).
OPACITY = {"opaque": None, "airy": 65, "dense": 90}

_DEFINE = re.compile(r"@define-color (\w+) ([^;]+);")
_CARD_RGBA = re.compile(r"rgba\(([^)]+), ([\d.]+)\)")

# Same numbers as JS: 70/100 prints "0.7", 100/100 prints "1", not "1.0".
_REINJECT = """
popover, dialog-host > dialog, window.dialog, window.messagedialog, window.nautilus-file-chooser,
overlay-split-view > .background, overlay-split-view > .overlay-pane {
    --window-bg-color: @iridescence_solid_window_bg_color;
    --view-bg-color: @iridescence_solid_view_bg_color;
    --headerbar-bg-color: @iridescence_solid_headerbar_bg_color;
    --headerbar-backdrop-color: @iridescence_solid_headerbar_backdrop_color;
    --sidebar-bg-color: @iridescence_solid_sidebar_bg_color;
    --sidebar-backdrop-color: @iridescence_solid_sidebar_backdrop_color;
    --secondary-sidebar-bg-color: @iridescence_solid_secondary_sidebar_bg_color;
    --secondary-sidebar-backdrop-color: @iridescence_solid_secondary_sidebar_backdrop_color;
}
window.view { background-color: alpha(@iridescence_solid_view_bg_color, @WINDOW_ALPHA@); }
window.nautilus-file-chooser { background-color: @iridescence_solid_window_bg_color; }
window.nautilus-file-chooser.view { background-color: @iridescence_solid_view_bg_color; }
.resources-columnview { background-color: @view_bg_color; }
.floating-bar, .floating-bar:backdrop { background-color: @iridescence_solid_view_bg_color; }
:root { --card-bg-color: @iridescence_solid_card_bg_color; }
scale:not(.color) > trough > slider, switch > slider { --view-bg-color: @iridescence_solid_view_bg_color; }
button.opaque, menubutton.opaque, splitbutton.opaque { --window-bg-color: @iridescence_solid_window_bg_color; }
banner, infobar { --window-bg-color: @iridescence_solid_window_bg_color; --sidebar-bg-color: @iridescence_solid_sidebar_bg_color; --secondary-sidebar-bg-color: @iridescence_solid_secondary_sidebar_bg_color; }
dnd tab { --headerbar-bg-color: @iridescence_solid_headerbar_bg_color; }
"""


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _number(value):
    return str(int(value)) if float(value).is_integer() else str(value)


def make_transparent_styles(source, opacity=65):
    if opacity is None:
        return source
    if not _is_int(opacity) or not 0 <= opacity <= 100:
        raise ValueError(f"Unknown transparency preset: {opacity}")

    def wrap(match):
        declaration, name, color = match.group(0), match.group(1), match.group(2)
        # Composite the card fill over a solid window so cards never go see-through.
        if name == "card_bg_color":
            composited = _CARD_RGBA.sub(r"mix(@iridescence_solid_window_bg_color, rgb(\1), \2)", color)
            return f"{declaration}\n    @define-color iridescence_solid_card_bg_color {composited};"
        if not SURFACES.match(name):
            return declaration
        if name == "window_bg_color":
            factor = _number(opacity / 100)
        elif "sidebar" in name:
            factor = "0.35"
        else:
            factor = "0.1"
        return (
            f"@define-color iridescence_solid_{name} {color};\n"
            f"    @define-color {name} alpha({color}, {factor});"
        )

    return _DEFINE.sub(wrap, source) + _REINJECT.replace("@WINDOW_ALPHA@", _number(opacity / 100))
