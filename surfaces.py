"""Which color symbols count as "surfaces" whose transparency we manage.

These are color-symbol names (not widget selectors), derived from libadwaita.
Python 3 stdlib only.
"""

import re

# Wrapped by the transparency transform (made translucent).
SURFACES = re.compile(
    r"^(?:window_bg|view_bg|headerbar_(?:bg|backdrop)|(?:secondary_)?sidebar_(?:bg|backdrop))_color$"
)

# Managed set: the wrapped surfaces plus the card fill (kept solid).
# Used to resolve the effective palette and to emit it in a stable order.
MANAGED = [
    "window_bg_color", "view_bg_color", "headerbar_bg_color", "headerbar_backdrop_color",
    "sidebar_bg_color", "sidebar_backdrop_color",
    "secondary_sidebar_bg_color", "secondary_sidebar_backdrop_color",
    "card_bg_color",
]


def is_managed(name):
    return name in MANAGED
