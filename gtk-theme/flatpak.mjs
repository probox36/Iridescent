// Automatic Flatpak access so sandboxed apps see the host GTK stylesheet.
//
// Adds a read-only grant for xdg-config/gtk-4.0 to the user's global Flatpak
// overrides, merging with (never clobbering) existing entries and recording what
// it added so it can be undone cleanly. Pure Node; no flatpak CLI required.
//
// Only one grant is needed: the generated stylesheet lives inside gtk-4.0.

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

export const GRANT = 'xdg-config/gtk-4.0:ro';

export function flatpakPaths() {
    const config = process.env.XDG_CONFIG_HOME || path.join(os.homedir(), '.config');
    const data = process.env.XDG_DATA_HOME || path.join(os.homedir(), '.local', 'share');
    return {
        override: path.join(data, 'flatpak', 'overrides', 'global'),
        state: path.join(config, 'iridescence-transparency', 'flatpak-state.json'),
    };
}

export function flatpakAvailable() {
    const data = process.env.XDG_DATA_HOME || path.join(os.homedir(), '.local', 'share');
    if (fs.existsSync(path.join(data, 'flatpak'))) return true;
    return (process.env.PATH || '').split(':').some(dir => dir && fs.existsSync(path.join(dir, 'flatpak')));
}

const pathOf = entry => entry.replace(/^!/, '').replace(/:(?:ro|rw|create)$/, '');

export function readEntries(text) {
    let section = null;
    for (const raw of text.split(/\r?\n/)) {
        const line = raw.trim();
        if (/^\[.*\]$/.test(line)) { section = line; continue; }
        if (section === '[Context]') {
            const match = line.match(/^filesystems\s*=\s*(.*)$/);
            if (match) return match[1].split(';').map(value => value.trim()).filter(Boolean);
        }
    }
    return [];
}

export function writeEntries(text, entries) {
    const eol = text.includes('\r\n') ? '\r\n' : '\n';
    const lines = text.length ? text.split(/\r?\n/) : [];
    const value = entries.map(entry => `${entry};`).join('');
    let section = null;
    let contextAt = -1;
    let filesystemsAt = -1;
    for (let i = 0; i < lines.length; i++) {
        const line = lines[i].trim();
        if (/^\[.*\]$/.test(line)) {
            section = line;
            if (section === '[Context]') contextAt = i;
            continue;
        }
        if (section === '[Context]' && filesystemsAt === -1 && /^filesystems\s*=/.test(line))
            filesystemsAt = i;
    }
    if (filesystemsAt !== -1) {
        if (entries.length) lines[filesystemsAt] = `filesystems=${value}`;
        else lines.splice(filesystemsAt, 1);
    } else if (entries.length) {
        if (contextAt !== -1) lines.splice(contextAt + 1, 0, `filesystems=${value}`);
        else {
            if (lines.length && lines[lines.length - 1].trim() !== '') lines.push('');
            lines.push('[Context]', `filesystems=${value}`);
        }
    }
    return lines.join(eol);
}

export function setFlatpakAccess({enabled, overrideFile, stateFile}) {
    const current = fs.existsSync(overrideFile) ? fs.readFileSync(overrideFile, 'utf8') : '';
    const saved = fs.existsSync(stateFile) ? JSON.parse(fs.readFileSync(stateFile, 'utf8')) : {added: []};
    if (!Array.isArray(saved.added) || saved.added.some(entry => entry !== GRANT))
        throw new Error('Invalid Iridescence Flatpak permission record');
    if (!enabled && saved.added.length === 0) return;

    let entries = readEntries(current);
    if (enabled) {
        for (const entry of entries)
            if (pathOf(entry) === pathOf(GRANT) && entry.startsWith('!'))
                throw new Error(`Flatpak access to ${pathOf(GRANT)} is explicitly blocked. Review that permission first.`);
        if (!entries.some(entry => pathOf(entry) === pathOf(GRANT))) {
            entries.push(GRANT);
            if (!saved.added.includes(GRANT)) saved.added.push(GRANT);
        }
        // Save ownership before writing the override, so a failed write stays undoable.
        fs.mkdirSync(path.dirname(stateFile), {recursive: true});
        fs.writeFileSync(stateFile, JSON.stringify(saved));
    } else {
        entries = entries.filter(entry => !saved.added.includes(entry));
    }

    const next = writeEntries(current, entries);
    if (next !== current || !fs.existsSync(overrideFile)) {
        fs.mkdirSync(path.dirname(overrideFile), {recursive: true});
        fs.writeFileSync(overrideFile, next);
    }
    if (!enabled) {
        fs.mkdirSync(path.dirname(stateFile), {recursive: true});
        fs.writeFileSync(stateFile, JSON.stringify({added: []}));
    }
}
