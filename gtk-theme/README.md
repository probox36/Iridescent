# Iridescence GTK transparency (static)

Standalone, Shell-free extraction of Iridescence's GTK4/libadwaita
**transparency**. It is a plain stylesheet plus a small Node generator:
no GNOME Shell, no extension, no daemon.

Windows, views and headerbars become translucent so the wallpaper shows through,
while cards, popovers, dialogs, file choosers and sliders keep solid fills for
readability. It manages **only transparency** — never the colors.

## How it plays with tint extensions

The generator resolves the effective surface palette from the stylesheet GTK
actually loads — `~/.config/gtk-4.0/gtk.css` and its `@import` chain — and takes
the last definition of each surface. So it works with **any** extension that
injects tint the way ChromaLeon does (a tinted `@define-color <surface> ...` in
the user `gtk.css`), without depending on that extension's file names: it reads
whatever is currently in effect.

Each surface is then re-declared one level up as `alpha(<current value>, X)` in
a file imported **after** the tint, so the tint survives and only opacity is
added. Because the wrapped value keeps its symbolic form
(`alpha(mix(#fafafb, @accent_bg_color, 0.07), 0.65)`), the accent stays live.

When no tint extension is present, the bundled palette is used, so the result is
**transparent Adwaita**. Tint scaling, outlines and shadows are not included.

> Re-run `node build.mjs` and re-install after changing the accent or tint
> strength, so the baked values follow the new palette.

## Layout

```
themes/gtk.css        Fallback palette (libadwaita's own surface colors, untinted)
surfaces.mjs          Which color symbols are surfaces; emission order
source.mjs            Resolver: gtk.css + @import chain -> effective surface palette
transparency.mjs      Pure transform: surface values -> alpha(), with solid re-injection
build.mjs             Generator: resolved palette -> dist/gtk-<preset>.css
install.sh            Copies a preset and adds one @import to ~/.config/gtk-4.0/gtk.css
tests/                Node test suite
dist/                 Generated stylesheets (not committed by hand)
```

## Build

```sh
node build.mjs                 # resolve from ~/.config/gtk-4.0/gtk.css
node build.mjs path/to/gtk.css # or an explicit entry point
```

Produces:

| File | Surface alpha |
| --- | --- |
| `dist/gtk-airy.css` | window 0.65 (default) |
| `dist/gtk-dense.css` | window 0.90 |
| `dist/gtk-opaque.css` | no transparency (palette only) |

Sidebars use 0.35 and other surfaces 0.10 in both translucent presets.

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
npm test          # or: node --test
```

## Notes

- GTK4 / libadwaita only. GTK3 apps are not supported.
- The resolver covers tint injected via `@define-color` (or `--*-bg-color`) in
  the user `gtk.css` chain — the ChromaLeon principle. It does not read tint
  injected purely at runtime with no stylesheet file.
- Transparency is visible because the compositor shows the wallpaper behind the
  window. Blur is a separate concern (e.g. Blur My Shell) and is not part of this.
