# Iridescence GTK transparency (static)

Standalone, Shell-free extraction of Iridescence's GTK4/libadwaita
**transparency**. It is a plain stylesheet plus a small Node core: no GNOME
Shell, no extension, no daemon.

Windows, views and headerbars become translucent so the wallpaper shows through,
while cards, popovers, dialogs, file choosers and sliders keep solid fills for
readability. It manages **only transparency** — never the colors.

## How it plays with tint extensions

The core resolves the effective surface palette from the stylesheet GTK actually
loads — `~/.config/gtk-4.0/gtk.css` and its `@import` chain — and takes the last
definition of each surface. So it works with **any** extension that injects tint
the way ChromaLeon does (a tinted `@define-color <surface> ...` in the user
`gtk.css`), without depending on that extension's file names: it reads whatever
is currently in effect.

Each surface is then re-declared one level up as `alpha(<current value>, X)` in
a file imported **after** the tint, so the tint survives and only opacity is
added. Because the wrapped value keeps its symbolic form
(`alpha(mix(#fafafb, @accent_bg_color, 0.07), 0.65)`), the accent stays live.

When no tint extension is present, the bundled palette is used, so the result is
**transparent Adwaita**. Tint scaling, outlines and shadows are not included.

> Re-run `apply` after changing the accent or tint strength, so the baked values
> follow the new palette.

## Layout

```
themes/gtk.css        Fallback palette (libadwaita's own surface colors, untinted)
surfaces.mjs          Which color symbols are surfaces; emission order
source.mjs            Resolver: gtk.css + @import chain -> effective surface palette
transparency.mjs      Pure transform: surface values -> alpha(), with solid re-injection
config.mjs            JSON config (transparency percentage) + defaults
install.mjs           Writes the stylesheet and manages the @import line
flatpak.mjs           Adds/removes the Flatpak read grant for gtk-4.0
cli.mjs               Commands: apply / disable / status / set
bin/                  CLI entry point
build.mjs             Standalone generator: dist/gtk-<preset>.css presets
install.sh            Shell-only fallback installer (no config, no Flatpak step)
tests/                Node test suite
dist/                 Generated stylesheets (not committed by hand)
```

## Config

`${XDG_CONFIG_HOME:-~/.config}/iridescence-transparency/config.json`

```json
{ "transparency": 35 }
```

`transparency` is an integer `0–100`. Internally the window fill is
`alpha(value, (100 - transparency) / 100)`, so `35` → window at 65% opacity,
`0` → fully opaque, `100` → fully transparent. Sidebars stay at 0.35 and other
surfaces at 0.10 relative to that. The file is optional: when it is absent the
default `{"transparency": 35}` is used, and `set` creates it.

## CLI

```sh
node bin/iridescence-transparency.mjs apply     # write the stylesheet + add the @import
node bin/iridescence-transparency.mjs status    # show config, install state, flatpak/source
node bin/iridescence-transparency.mjs set transparency 20
node bin/iridescence-transparency.mjs disable   # remove the @import and the Flatpak grant
```

`apply` resolves the current palette, writes
`~/.config/gtk-4.0/iridescence-transparency.css`, adds one import line to
`~/.config/gtk-4.0/gtk.css` **after the last existing `@import`**, and then
grants Flatpak access (below). Placing it last matters: GTK resolves
`@define-color` last-wins, so a tint extension imported after us would override
the `alpha(...)` values we re-declare. It is idempotent: re-running replaces the
stylesheet and rewrites the same single import line. A user-managed `gtk.css`
symlink is refused rather than clobbered.

**Log out and back in** (or restart apps) after a change — GTK caches its
stylesheet and a running app will not refresh on its own. This is the manual
equivalent of the original extension's High Contrast refresh trick.

### Flatpak apps

`apply` grants sandboxed apps read access to the host GTK config so they see the
theme too, by adding `xdg-config/gtk-4.0:ro` to
`~/.local/share/flatpak/overrides/global`. It merges with (never clobbers)
existing entries and records what it added, so `disable` removes **only** its own
grant. If `xdg-config/gtk-4.0` is explicitly blocked with `!`, it refuses and
asks you to review that permission. The step is skipped when Flatpak is absent,
and is never fatal to the rest of `apply`. Apps need one restart to pick it up.

## Usage walkthrough (current state)

Turn the effect on and set a level:

```sh
node bin/iridescence-transparency.mjs set transparency 20   # writes config.json
node bin/iridescence-transparency.mjs apply                 # renders + installs
```

`set` only writes the config; `apply` is what renders the stylesheet. Editing
`config.json` by hand works too — run `apply` afterwards. Nothing re-renders on
its own yet; that is a separate, later piece.

Turn it off (rollback) — `disable`:

```sh
node bin/iridescence-transparency.mjs disable
```

| what | what happens |
| --- | --- |
| our `@import` line | removed from `gtk.css` by marker; nothing else in the file is touched |
| our stylesheet | overwritten with a one-line comment stub (the file is kept) |
| our Flatpak grant | removed — only the entry recorded as ours |
| your tint extension | untouched, keeps working |

The effect is fully gone and `gtk.css` is back to your own content, so the tint
scheme is never harmed. Turning it back on is just `apply`.

To confirm it is off, check that the `iridescence-transparency` marker line is
gone from `~/.config/gtk-4.0/gtk.css`. Note that `status` prints `installed:`
from the mere existence of our stylesheet file, and that file survives `disable`
as a stub — so `installed:` alone does not mean the effect is active.

Full removal (there is no `uninstall` command yet — do it by hand):

```sh
node bin/iridescence-transparency.mjs disable
rm ~/.config/gtk-4.0/iridescence-transparency.css
rm -r ~/.config/iridescence-transparency
```

What `disable` leaves behind: the stub stylesheet, `config.json` (only if `set`
was ever run) and `flatpak-state.json`. `gtk.css` may also keep a blank line
where our import used to be — the edit is line-based, not a byte-exact restore.

## Build (standalone presets)

```sh
node build.mjs                 # resolve from ~/.config/gtk-4.0/gtk.css
node build.mjs path/to/gtk.css # or an explicit entry point
```

| File | Surface alpha |
| --- | --- |
| `dist/gtk-airy.css` | window 0.65 (default) |
| `dist/gtk-dense.css` | window 0.90 |
| `dist/gtk-opaque.css` | no transparency (palette only) |

`install.sh [preset]` copies one of these and adds the `@import` (after the last
existing one) — the shell-only path, with no config file and no Flatpak step.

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
- The Node runtime is a deliberate MVP choice; the core is meant to be ported to
  a Python 3 stdlib equivalent later, keeping the same config and CLI contract.
