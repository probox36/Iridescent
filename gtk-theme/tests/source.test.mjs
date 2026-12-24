import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {readWithImports, extractManaged, resolvePalette} from '../source.mjs';
import {HEADER} from '../install.mjs';

function fixture(files) {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'iridescence-src-'));
    for (const [name, content] of Object.entries(files))
        fs.writeFileSync(path.join(dir, name), content);
    return dir;
}

const TINTED = `
/* ChromaLeon-like header comment */
@media (prefers-color-scheme: light) {
    @define-color window_bg_color mix(#fafafb, @accent_bg_color, 0.12);
    @define-color card_bg_color mix(#ffffff, @accent_bg_color, 0.06);
}
@media (prefers-color-scheme: dark) {
    @define-color window_bg_color mix(#222226, @accent_bg_color, 0.10);
}
`;

test('readWithImports inlines relative @import chains', () => {
    const dir = fixture({
        'gtk.css': '\n\n/* CustomAccentExtension Start */\n@import url("custom-accent.css");\n/* CustomAccentExtension End */\n',
        'custom-accent.css': TINTED,
    });
    const text = readWithImports(path.join(dir, 'gtk.css'));
    assert.match(text, /mix\(#fafafb, @accent_bg_color, 0\.12\)/);
    assert.match(text, /mix\(#222226, @accent_bg_color, 0\.10\)/);
});

test('extractManaged separates light/dark and takes the last definition', () => {
    const map = extractManaged(`
        @media (prefers-color-scheme: light) {
            @define-color window_bg_color #aaa;
            @define-color window_bg_color #bbb;
        }
        @media (prefers-color-scheme: dark) { @define-color window_bg_color #111; }
    `);
    assert.equal(map.get('light|window_bg_color'), '#bbb');
    assert.equal(map.get('dark|window_bg_color'), '#111');
});

test('extractManaged reads the --*-bg-color form', () => {
    const map = extractManaged(':root { --secondary-sidebar-bg-color: #123456; }');
    assert.equal(map.get('|secondary_sidebar_bg_color'), '#123456');
});

test('resolvePalette lets the user palette win, bundled palette fills the rest', () => {
    const dir = fixture({
        'gtk.css': '@import url("custom-accent.css");',
        'custom-accent.css': TINTED,
    });
    const {palette, found} = resolvePalette({entry: path.join(dir, 'gtk.css')});
    assert.equal(found, true);
    assert.match(palette, /@define-color window_bg_color mix\(#fafafb, @accent_bg_color, 0\.12\);/);
    assert.match(palette, /@define-color sidebar_bg_color #ebebed;/);
});

test('resolvePalette falls back to the bundled palette when the entry is missing', () => {
    const {palette, found} = resolvePalette({entry: '/nonexistent/gtk.css'});
    assert.equal(found, false);
    assert.match(palette, /@define-color window_bg_color #fafafb;/);
});

const GENERATED_LOOKALIKE = `${HEADER}@define-color iridescence_solid_window_bg_color alpha(#fafafb, 0.7);
@define-color window_bg_color alpha(#fafafb, 0.7);
popover { --window-bg-color: @iridescence_solid_window_bg_color; }
`;

test('readWithImports skips the generated stylesheet', () => {
    const dir = fixture({'iridescence-transparency.css': GENERATED_LOOKALIKE});
    assert.equal(readWithImports(path.join(dir, 'iridescence-transparency.css')), '');
});

test('resolvePalette ignores its own output, so apply cannot compound alpha()', () => {
    const dir = fixture({
        'gtk.css': '@import url("custom-accent.css");\n@import url("iridescence-transparency.css");\n',
        'custom-accent.css': TINTED,
        'iridescence-transparency.css': GENERATED_LOOKALIKE,
    });
    const {palette} = resolvePalette({entry: path.join(dir, 'gtk.css')});
    assert.match(palette, /@define-color window_bg_color mix\(#fafafb, @accent_bg_color, 0\.12\);/);
    assert.doesNotMatch(palette, /alpha\(/);
    assert.doesNotMatch(palette, /iridescence_solid/);
});
