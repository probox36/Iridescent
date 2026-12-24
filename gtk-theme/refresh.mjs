// Nudge running GTK applications to re-read the user stylesheet.
//
// GTK reads ~/.config/gtk-4.0/gtk.css once at startup and does not watch the
// file, so a regenerated stylesheet stays invisible until the app restarts.
// Flipping a setting that GTK listens to makes every running app reload its
// theme provider, and therefore re-read gtk.css.
//
// High contrast is used because it is the key the original extension pulsed and
// because it leaves color-scheme alone — tint extensions react to that one.
// Measured on a live sandboxed GTK4 app (2026-12-24): one pulse makes it
// re-parse the stylesheet, so this reaches Flatpak apps too.

import {execFileSync} from 'node:child_process';

export const KEY = 'org.gnome.desktop.a11y.interface';
export const NAME = 'high-contrast';
// GTK coalesces a flip and its revert inside one loop, so the two writes are
// separated by a real pause instead.
export const HOLD = 200;

const gsettings = args => execFileSync('gsettings', args, {encoding: 'utf8'}).trim();

function pause(ms) {
    Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
}

// Flip the setting away and back. Returns the value it found, which is also the
// value left behind. Never changes the setting permanently.
export function refresh({key = KEY, name = NAME, hold = HOLD, run = gsettings, wait = pause, log = console.log} = {}) {
    let original;
    try {
        original = run(['get', key, name]);
    } catch (error) {
        throw new Error(`GTK refresh needs the gsettings command on PATH. ${error.message}`);
    }
    if (original !== 'true' && original !== 'false')
        throw new Error(`Unexpected value for ${key} ${name}: ${original}`);
    const flipped = original === 'true' ? 'false' : 'true';
    try {
        run(['set', key, name, flipped]);
        wait(hold);
    } finally {
        try {
            run(['set', key, name, original]);
        } catch (error) {
            throw new Error(`Could not restore ${name} — set it back in Settings → Accessibility. ${error.message}`);
        }
    }
    log(`refresh: pulsed ${name} ${original} → ${flipped} → ${original}; running apps re-read the stylesheet`);
    return {original, key, name, hold};
}
