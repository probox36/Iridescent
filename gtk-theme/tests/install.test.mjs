import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {setImport, MARKER} from '../install.mjs';

function fixture(text) {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'iridescence-inst-'));
    const gtkCss = path.join(dir, 'gtk.css');
    const stylesheet = path.join(dir, 'iridescence-transparency.css');
    if (text !== null) fs.writeFileSync(gtkCss, text);
    return {gtkCss, stylesheet};
}

const read = file => fs.readFileSync(file, 'utf8');

test('is inserted after the last @import so our alpha() wins', () => {
    const {gtkCss, stylesheet} = fixture('@import url("custom-accent.css");\n\n/* tail */\n');
    setImport(true, {gtkCss, stylesheet});
    const text = read(gtkCss);
    assert.ok(text.indexOf('custom-accent.css') < text.indexOf(MARKER));
    assert.match(text, /^@import url\("custom-accent\.css"\);\n@import url\("iridescence-transparency\.css"\); \/\* iridescence-transparency \*\//);
});

test('appends when there is no import to follow', () => {
    const {gtkCss, stylesheet} = fixture('/* nothing here */\n');
    setImport(true, {gtkCss, stylesheet});
    assert.match(read(gtkCss), /@import url\("iridescence-transparency\.css"\);/);
});

test('creates gtk.css when it does not exist', () => {
    const {gtkCss, stylesheet} = fixture(null);
    setImport(true, {gtkCss, stylesheet});
    assert.ok(read(gtkCss).includes(MARKER));
});

test('is idempotent', () => {
    const {gtkCss, stylesheet} = fixture('@import url("custom-accent.css");\n');
    setImport(true, {gtkCss, stylesheet});
    const once = read(gtkCss);
    setImport(true, {gtkCss, stylesheet});
    assert.equal(read(gtkCss), once);
});

test('removal leaves the rest intact', () => {
    const {gtkCss, stylesheet} = fixture('@import url("custom-accent.css");\n');
    setImport(true, {gtkCss, stylesheet});
    setImport(false, {gtkCss, stylesheet});
    assert.equal(read(gtkCss), '@import url("custom-accent.css");\n');
});

test('refuses a user-managed symlink', () => {
    const {gtkCss, stylesheet} = fixture(null);
    const real = path.join(path.dirname(gtkCss), 'real.css');
    fs.writeFileSync(real, '');
    fs.symlinkSync(real, gtkCss);
    assert.throws(() => setImport(true, {gtkCss, stylesheet}), /symlink/);
});
