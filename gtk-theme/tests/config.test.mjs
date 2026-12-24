import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {DEFAULTS, normalize, loadConfig, saveConfig} from '../config.mjs';

const tmp = () => fs.mkdtempSync(path.join(os.tmpdir(), 'iridescence-cfg-'));

test('defaults when the file is missing', () => {
    assert.deepEqual(loadConfig(path.join(tmp(), 'nope.json')), DEFAULTS);
});

test('round-trips a saved config', () => {
    const file = path.join(tmp(), 'config.json');
    saveConfig({transparency: 42}, file);
    assert.deepEqual(loadConfig(file), {transparency: 42});
});

test('defaults a missing field', () => {
    assert.deepEqual(normalize({}), DEFAULTS);
});

test('rejects out-of-range transparency', () => {
    assert.throws(() => normalize({transparency: 150}), /between 0 and 100/);
    assert.throws(() => normalize({transparency: 1.5}), /between 0 and 100/);
});
