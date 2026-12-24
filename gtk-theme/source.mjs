// Resolves the effective surface palette from the user's GTK4 stylesheet.
//
// Instead of reading one hardcoded file (e.g. ChromaLeon's custom-accent.css),
// it reads what GTK actually loads — ~/.config/gtk-4.0/gtk.css — follows its
// @import chain in cascade order, and takes the last definition of each surface.
// That works with any extension that injects tint via the user gtk.css.
//
// Pure Node: no GNOME Shell, no GJS.

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {MANAGED, isManaged} from './surfaces.mjs';
import {GENERATED} from './install.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const IMPORT = /@import\s+(?:url\(\s*)?(["']?)([^"'()\s]+)\1\s*\)?\s*;/g;

export function defaultEntry() {
    const config = process.env.XDG_CONFIG_HOME || path.join(os.homedir(), '.config');
    return path.join(config, 'gtk-4.0', 'gtk.css');
}

// Read a stylesheet and inline its @import chain, preserving cascade order.
// Paths are resolved relative to the importing file; file:// URIs are accepted.
// Our own generated stylesheet is skipped: it sits in the same chain, so reading
// it back would wrap another alpha() around the previous run's result.
export function readWithImports(filePath, seen = new Set()) {
    const resolved = path.resolve(filePath);
    if (seen.has(resolved)) return '';
    seen.add(resolved);
    let text;
    try {
        text = fs.readFileSync(resolved, 'utf8');
    } catch {
        return '';
    }
    if (text.includes(GENERATED)) return '';
    return text.replace(IMPORT, (_match, _quote, target) => {
        const imported = target.startsWith('file://') ? fileURLToPath(target) : path.resolve(path.dirname(resolved), target);
        return readWithImports(imported, seen);
    });
}

function mediaKey(prelude) {
    if (/prefers-color-scheme\s*:\s*dark/i.test(prelude)) return 'dark';
    if (/prefers-color-scheme\s*:\s*light/i.test(prelude)) return 'light';
    return prelude.replace(/\s+/g, ' ').trim();
}

// Extract managed surface definitions from CSS text, keyed by "context|name"
// (context is the enclosing prefers-color-scheme, or ""), last definition wins.
export function extractManaged(css) {
    const clean = css.replace(/\/\*[\s\S]*?\*\//g, '');
    const found = new Map();
    const stack = [];
    let buffer = '';

    const context = () => {
        for (let i = stack.length - 1; i >= 0; i--)
            if (/^\s*@media/i.test(stack[i])) return mediaKey(stack[i]);
        return '';
    };
    const handle = text => {
        const statement = text.trim();
        if (!statement) return;
        const define = statement.match(/^@define-color\s+([\w-]+)\s+([\s\S]+)$/);
        const custom = statement.match(/^--([\w-]+)\s*:\s*([\s\S]+)$/);
        const name = define ? define[1] : custom ? custom[1].replace(/-/g, '_') : null;
        const value = (define ? define[2] : custom ? custom[2] : '').trim();
        if (name && isManaged(name)) found.set(`${context()}|${name}`, value);
    };

    for (const char of clean) {
        if (char === '{') { stack.push(buffer); buffer = ''; }
        else if (char === '}') { handle(buffer); buffer = ''; stack.pop(); }
        else if (char === ';') { handle(buffer); buffer = ''; }
        else buffer += char;
    }
    handle(buffer);
    return found;
}

function emitPalette(map) {
    const byContext = new Map();
    for (const [key, value] of map) {
        const split = key.indexOf('|');
        const context = key.slice(0, split);
        if (!byContext.has(context)) byContext.set(context, new Map());
        byContext.get(context).set(key.slice(split + 1), value);
    }
    const known = ['', 'light', 'dark'];
    const contexts = [...known.filter(c => byContext.has(c)), ...[...byContext.keys()].filter(c => !known.includes(c))];
    let out = '';
    for (const context of contexts) {
        const defs = MANAGED.filter(name => byContext.get(context).has(name))
            .map(name => `@define-color ${name} ${byContext.get(context).get(name)};`);
        if (!defs.length) continue;
        if (context === '') out += defs.join('\n') + '\n';
        else out += `@media (prefers-color-scheme: ${context}) {\n    ${defs.join('\n    ')}\n}\n`;
    }
    return out;
}

// Merge the bundled palette with the effective user palette (user wins per
// context+name). Returns {palette, found} where found reports whether the user
// stylesheet defined any managed surface.
export function resolvePalette({entry = defaultEntry(), fallback} = {}) {
    const fallbackCss = fallback ?? fs.readFileSync(path.join(HERE, 'themes', 'gtk.css'), 'utf8');
    const merged = extractManaged(fallbackCss);
    const effective = entry ? extractManaged(readWithImports(entry)) : new Map();
    for (const [key, value] of effective) merged.set(key, value);
    return {palette: emitPalette(merged), found: effective.size > 0};
}
