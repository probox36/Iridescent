# Iridescence GTK transparency (static)

Standalone extraction of Iridescence's GTK4/libadwaita **transparency** styling.
It is a plain stylesheet: no GNOME Shell, no extension, no daemon, no runtime.

Windows, views and headerbars become translucent so the wallpaper shows through,
while cards, popovers, dialogs, file choosers and sliders keep solid fills for
readability. This is **transparent Adwaita**: surfaces use libadwaita's own
colors verbatim (no accent tint), and the accent is left to appear only where
libadwaita itself uses it. Tint scaling, outlines and shadows from the original
project are **not** included.

## Layout

```
themes/gtk.css        Base palette (libadwaita's own surface colors, untinted)
transparency.mjs      Pure transform: surface colors -> alpha(), with solid re-injection
build.mjs             Generator: themes/gtk.css -> dist/gtk-<preset>.css
install.sh            Copies a preset and adds one @import to ~/.config/gtk-4.0/gtk.css
tests/                Node test suite
dist/                 Generated stylesheets (not committed by hand)
```

## Build

```sh
node build.mjs
```

Produces:

| File | Surface alpha |
| --- | --- |
| `dist/gtk-airy.css` | window 0.65 (default) |
| `dist/gtk-dense.css` | window 0.90 |
| `dist/gtk-opaque.css` | no transparency (base palette only) |

Sidebars use 0.35 and other surfaces 0.10 in both translucent presets; these
values come from the original project and are tuned for the glass look.

## Install

```sh
./install.sh            # airy (default)
./install.sh dense      # or opaque
```

This writes `~/.config/gtk-4.0/iridescence-transparency.css` and prepends one
`@import` line to `~/.config/gtk-4.0/gtk.css`. Existing rules are left intact.
If `gtk.css` is a symlink, the script refuses and prints the line to add manually.

**Log out and back in** (or restart apps) — GTK caches its stylesheet and a
running app will not update on its own. This is the manual equivalent of the
original extension's High Contrast refresh trick.

### Flatpak apps

Grant read access once so sandboxed apps see the theme:

```sh
flatpak override --user --filesystem=xdg-config/gtk-4.0:ro
```

## Uninstall

Delete `~/.config/gtk-4.0/iridescence-transparency.css` and the `@import` line
from `~/.config/gtk-4.0/gtk.css`.

## Test

```sh
node --test tests/
```

## Notes

- GTK4 / libadwaita only. GTK3 apps are not supported.
- No tint: `@accent_bg_color` is still supplied by libadwaita and used where
  libadwaita uses it (selection, suggested actions, switches); it is never mixed
  into the surfaces. Only the transparency is baked in.
- Transparency is visible because the compositor shows the wallpaper behind the
  window. Blur is a separate concern (e.g. Blur My Shell) and is not part of this.
