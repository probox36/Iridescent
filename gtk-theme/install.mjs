// Filesystem side of the core: where the generated stylesheet lives and how the
// @import line in ~/.config/gtk-4.0/gtk.css is managed. Pure Node.

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

export const MARKER = '/* iridescence-transparency */';

// First line of the generated stylesheet. The resolver uses it to recognise —
// and skip — its own output when it shows up in the @import chain.
export const GENERATED = 'Iridescence transparency — generated';
export const HEADER = `/* ${GENERATED}. Do not edit by hand. */\n`;

export function configHome() {
    return process.env.XDG_CONFIG_HOME || path.join(os.homedir(), '.config');
}

export function gtkDir() {
    return path.join(configHome(), 'gtk-4.0');
}

export function gtkCssPath() {
    return path.join(gtkDir(), 'gtk.css');
}

export function stylesheetPath() {
    return path.join(gtkDir(), 'iridescence-transparency.css');
}

export function writeStylesheet(css, file = stylesheetPath()) {
    fs.mkdirSync(path.dirname(file), {recursive: true});
    fs.writeFileSync(file, css);
}

export function clearStylesheet(file = stylesheetPath()) {
    if (fs.existsSync(file))
        fs.writeFileSync(file, '/* Iridescence transparency is disabled. */\n');
}

// Add or remove our single @import line in gtk.css. Idempotent; other content is
// preserved; a user-managed symlink is refused rather than clobbered.
//
// The line is inserted *after* the last existing @import, not at the top: GTK
// resolves @define-color last-wins, so a tint extension imported after us would
// otherwise override the alpha() values we re-declare.
export function setImport(enabled, {gtkCss = gtkCssPath(), stylesheet = stylesheetPath()} = {}) {
    if (fs.existsSync(gtkCss) && fs.lstatSync(gtkCss).isSymbolicLink())
        throw new Error('gtk.css is a user-managed symlink. Add the Iridescence import manually.');
    const line = `@import url("${path.basename(stylesheet)}"); ${MARKER}`;
    const text = fs.existsSync(gtkCss) ? fs.readFileSync(gtkCss, 'utf8') : '';
    const bom = text.startsWith('\uFEFF') ? '\uFEFF' : '';
    const eol = text.includes('\r\n') ? '\r\n' : '\n';
    const escaped = MARKER.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    let body = text.slice(bom.length).replace(new RegExp(`^.*${escaped}.*\\r?\\n?`, 'gm'), '');
    if (enabled) {
        const last = [...body.matchAll(/^[^\S\r\n]*@import\b[^\n]*$/gm)].at(-1);
        if (last) {
            const at = last.index + last[0].length;
            body = `${body.slice(0, at)}${eol}${line}${body.slice(at)}`;
        } else {
            body = body === '' || body.endsWith('\n') ? `${body}${line}${eol}` : `${body}${eol}${line}${eol}`;
        }
    }
    const next = bom + body;
    if (next !== text) {
        fs.mkdirSync(path.dirname(gtkCss), {recursive: true});
        fs.writeFileSync(gtkCss, next);
    }
}
