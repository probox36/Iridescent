#!/usr/bin/env bash
# Installs a generated Iridescence GTK transparency preset as a separate file
# and adds one @import line (after the last existing import) to
# ~/.config/gtk-4.0/gtk.css.
#
# Usage: ./install.sh [airy|dense|opaque]   (default: airy)
set -euo pipefail

preset="${1:-airy}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
src="$here/dist/gtk-$preset.css"
if [ ! -f "$src" ]; then
    echo "Unknown preset: $preset (expected one of: airy, dense, opaque)." >&2
    echo "Run 'node build.mjs' first if dist/ is missing." >&2
    exit 1
fi

cfg="${XDG_CONFIG_HOME:-$HOME/.config}"
gtkdir="$cfg/gtk-4.0"
dest="$gtkdir/iridescence-transparency.css"
main="$gtkdir/gtk.css"
marker="/* iridescence-transparency */"
line="@import url(\"file://$dest\"); $marker"

mkdir -p "$gtkdir"
if [ -L "$main" ]; then
    echo "gtk.css is a user-managed symlink; add this line manually:" >&2
    echo "  $line" >&2
    exit 1
fi

cp "$src" "$dest"
touch "$main"
if grep -qF "$marker" "$main"; then
    echo "Import already present in $main"
else
    # Insert after the last @import: GTK resolves @define-color last-wins, so a
    # tint extension imported after us would override our alpha() values.
    tmp="$(mktemp "$gtkdir/.gtk.css.XXXXXX")"
    awk -v line="$line" '
        { row[NR] = $0 }
        /^[[:space:]]*@import/ { last = NR }
        END {
            for (i = 1; i <= NR; i++) {
                print row[i]
                if (i == last) print line
            }
            if (last == 0) print line
        }
    ' "$main" > "$tmp" && mv "$tmp" "$main"
    echo "Added import to $main"
fi

echo "Installed '$preset' to $dest"
echo
echo "Log out and back in (or restart apps) to see the change."
echo "GTK caches its stylesheet, so a running app will not update on its own."
echo
echo "For Flatpak apps, grant read access once:"
echo "  flatpak override --user --filesystem=xdg-config/gtk-4.0:ro"
echo
echo "To remove, delete $dest and the import line from $main."
