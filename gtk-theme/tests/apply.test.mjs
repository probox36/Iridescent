import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const bin = path.join(root, 'bin', 'iridescence-transparency.mjs');

const run = (args, env) => execFileSync('node', [bin, ...args], {env, encoding: 'utf8'});

function sandbox() {
    const home = fs.mkdtempSync(path.join(os.tmpdir(), 'iridescence-e2e-'));
    const config = path.join(home, 'config');
    const data = path.join(home, 'data');
    fs.mkdirSync(path.join(data, 'flatpak'), {recursive: true}); // make flatpak look installed
    fs.mkdirSync(path.join(config, 'gtk-4.0'), {recursive: true});
    fs.writeFileSync(path.join(config, 'gtk-4.0', 'custom-accent.css'),
        '@media (prefers-color-scheme: dark) { @define-color window_bg_color mix(#222226, @accent_bg_color, 0.1); }\n');
    fs.writeFileSync(path.join(config, 'gtk-4.0', 'gtk.css'), '@import url("custom-accent.css");\n');
    fs.mkdirSync(path.join(config, 'iridescence-transparency'), {recursive: true});
    fs.writeFileSync(path.join(config, 'iridescence-transparency', 'config.json'), JSON.stringify({transparency: 40}));
    return {config, data, env: {...process.env, HOME: home, XDG_CONFIG_HOME: config, XDG_DATA_HOME: data}};
}

test('apply writes a translucent stylesheet carrying the user tint', () => {
    const {config, data, env} = sandbox();
    run(['apply'], env);
    const css = fs.readFileSync(path.join(config, 'gtk-4.0', 'iridescence-transparency.css'), 'utf8');
    assert.match(css, /alpha\(mix\(#222226, @accent_bg_color, 0\.1\), 0\.6\)/);
    const gtk = fs.readFileSync(path.join(config, 'gtk-4.0', 'gtk.css'), 'utf8');
    assert.match(gtk, /iridescence-transparency\.css/);
    // Must come after the tint import, or its opaque @define-color wins.
    assert.ok(gtk.indexOf('custom-accent.css') < gtk.indexOf('iridescence-transparency.css'));
    const override = fs.readFileSync(path.join(data, 'flatpak', 'overrides', 'global'), 'utf8');
    assert.match(override, /xdg-config\/gtk-4\.0:ro/);
});

test('disable removes the import and the flatpak grant, keeping the user import', () => {
    const {config, data, env} = sandbox();
    run(['apply'], env);
    run(['disable'], env);
    const gtk = fs.readFileSync(path.join(config, 'gtk-4.0', 'gtk.css'), 'utf8');
    assert.doesNotMatch(gtk, /iridescence-transparency\.css/);
    assert.match(gtk, /custom-accent\.css/);
    const override = fs.readFileSync(path.join(data, 'flatpak', 'overrides', 'global'), 'utf8');
    assert.doesNotMatch(override, /gtk-4\.0:ro/);
});
