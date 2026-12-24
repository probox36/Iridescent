import {test} from 'node:test';
import assert from 'node:assert/strict';
import {refresh, KEY, NAME, HOLD} from '../refresh.mjs';

const quiet = () => {};

function recorder(initial) {
    const calls = [];
    let value = initial;
    return {
        calls,
        value: () => value,
        run(args) {
            calls.push(args.join(' '));
            if (args[0] === 'set') value = args[3];
            return value;
        },
    };
}

test('pulses high contrast away and back', () => {
    const r = recorder('false');
    let held = 0;
    const result = refresh({run: r.run, wait: ms => (held = ms), log: quiet});
    assert.deepEqual(r.calls, [
        `get ${KEY} ${NAME}`,
        `set ${KEY} ${NAME} true`,
        `set ${KEY} ${NAME} false`,
    ]);
    assert.equal(held, HOLD);
    assert.equal(r.value(), 'false');
    assert.equal(result.original, 'false');
});

test('inverts from an enabled state', () => {
    const r = recorder('true');
    refresh({run: r.run, wait: () => {}, log: quiet});
    assert.deepEqual(r.calls.slice(1), [`set ${KEY} ${NAME} false`, `set ${KEY} ${NAME} true`]);
    assert.equal(r.value(), 'true');
});

test('restores the setting when the pulse write fails', () => {
    const r = recorder('false');
    const run = args => {
        if (args[0] === 'set' && args[3] === 'true') {
            r.calls.push(args.join(' '));
            throw new Error('dbus down');
        }
        return r.run(args);
    };
    assert.throws(() => refresh({run, wait: () => {}, log: quiet}), /dbus down/);
    assert.equal(r.value(), 'false');
    assert.ok(r.calls.includes(`set ${KEY} ${NAME} false`));
});

test('reports a missing gsettings instead of a raw spawn error', () => {
    const run = () => { throw new Error('spawnSync gsettings ENOENT'); };
    assert.throws(() => refresh({run, wait: () => {}, log: quiet}), /gsettings command on PATH/);
});

test('refuses an unexpected value', () => {
    const run = () => 'maybe';
    assert.throws(() => refresh({run, wait: () => {}, log: quiet}), /Unexpected value/);
});
