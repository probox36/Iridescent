import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {makeTransparentStyles} from '../transparency.mjs';

const dir = path.dirname(fileURLToPath(import.meta.url));
const source = fs.readFileSync(path.join(dir, '..', 'themes', 'gtk.css'), 'utf8');

test('opaque keeps the source untouched', () => {
    assert.equal(makeTransparentStyles(source, null), source);
});

test('airy makes the window surface translucent at 65%', () => {
    const css = makeTransparentStyles(source, 65);
    assert.match(css, /@define-color window_bg_color alpha\(#fafafb, 0\.65\);/);
    assert.match(css, /@define-color iridescence_solid_window_bg_color #fafafb;/);
    assert.match(css, /window\.view \{ background-color: alpha\(@iridescence_solid_view_bg_color, 0\.65\); \}/);
});

test('dense uses 90%', () => {
    const css = makeTransparentStyles(source, 90);
    assert.match(css, /window\.view \{ background-color: alpha\(@iridescence_solid_view_bg_color, 0\.9\); \}/);
});

test('cards stay solid by compositing over the window', () => {
    const css = makeTransparentStyles(source, 65);
    assert.match(css, /@define-color iridescence_solid_card_bg_color mix\(@iridescence_solid_window_bg_color, rgb\(255, 255, 255\), 0\.08\);/);
});

test('surfaces carry no accent tint', () => {
    const css = makeTransparentStyles(source, 65);
    for (const line of css.split('\n'))
        if (line.includes('@accent_bg_color'))
            assert.match(line, /theme_selected_bg_color/, `accent leaked outside selection: ${line.trim()}`);
});

test('every referenced solid color is defined', () => {
    const css = makeTransparentStyles(source, 65);
    const defined = new Set([...css.matchAll(/@define-color\s+(iridescence_solid_\w+)/g)].map(m => m[1]));
    const referenced = new Set([...css.matchAll(/@(iridescence_solid_\w+)/g)].map(m => m[1]));
    for (const name of referenced)
        assert.ok(defined.has(name), `referenced but never defined: @${name}`);
    assert.ok(defined.size >= 9, `expected at least 9 solid surfaces, got ${defined.size}`);
});

test('rejects an unknown opacity', () => {
    assert.throws(() => makeTransparentStyles(source, 150), /Unknown transparency preset/);
});
