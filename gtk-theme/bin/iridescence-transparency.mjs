#!/usr/bin/env node
import {apply, disable, refresh, set, status} from '../cli.mjs';

const [command = 'apply', ...rest] = process.argv.slice(2);

try {
    if (command === 'apply') apply();
    else if (command === 'disable') disable();
    else if (command === 'status') status();
    else if (command === 'refresh') refresh();
    else if (command === 'set') set({[rest[0]]: Number(rest[1])});
    else {
        console.error(`Unknown command: ${command}`);
        console.error('Usage: iridescence-transparency [apply|disable|refresh|status|set transparency <0-100>]');
        process.exitCode = 2;
    }
} catch (error) {
    console.error(`error: ${error.message}`);
    process.exitCode = 1;
}
