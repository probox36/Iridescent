import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {GRANT, readEntries, setFlatpakAccess} from '../flatpak.mjs';

function paths() {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'iridescence-fp-'));
    return {overrideFile: path.join(dir, 'overrides', 'global'), stateFile: path.join(dir, 'state.json')};
}

test('enable adds the grant and records ownership', () => {
    const {overrideFile, stateFile} = paths();
    setFlatpakAccess({enabled: true, overrideFile, stateFile});
    assert.deepEqual(readEntries(fs.readFileSync(overrideFile, 'utf8')), [GRANT]);
    assert.deepEqual(JSON.parse(fs.readFileSync(stateFile, 'utf8')).added, [GRANT]);
});

test('enable merges with existing entries', () => {
    const {overrideFile, stateFile} = paths();
    fs.mkdirSync(path.dirname(overrideFile), {recursive: true});
    fs.writeFileSync(overrideFile, '[Context]\nfilesystems=xdg-config/gtk-3.0:ro;\n');
    setFlatpakAccess({enabled: true, overrideFile, stateFile});
    assert.deepEqual(readEntries(fs.readFileSync(overrideFile, 'utf8')), ['xdg-config/gtk-3.0:ro', GRANT]);
});

test('disable removes only what we added', () => {
    const {overrideFile, stateFile} = paths();
    fs.mkdirSync(path.dirname(overrideFile), {recursive: true});
    fs.writeFileSync(overrideFile, '[Context]\nfilesystems=xdg-config/gtk-3.0:ro;\n');
    setFlatpakAccess({enabled: true, overrideFile, stateFile});
    setFlatpakAccess({enabled: false, overrideFile, stateFile});
    assert.deepEqual(readEntries(fs.readFileSync(overrideFile, 'utf8')), ['xdg-config/gtk-3.0:ro']);
});

test('refuses when the path is explicitly blocked', () => {
    const {overrideFile, stateFile} = paths();
    fs.mkdirSync(path.dirname(overrideFile), {recursive: true});
    fs.writeFileSync(overrideFile, '[Context]\nfilesystems=!xdg-config/gtk-4.0;\n');
    assert.throws(() => setFlatpakAccess({enabled: true, overrideFile, stateFile}), /blocked/);
});
