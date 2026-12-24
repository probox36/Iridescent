// Configuration for the transparency core: a single JSON file the tool reads.
// Pure Node, no GNOME, no external deps.

import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

export const DEFAULTS = {transparency: 35};

export function configDir() {
    const base = process.env.XDG_CONFIG_HOME || path.join(os.homedir(), '.config');
    return path.join(base, 'iridescence-transparency');
}

export function configPath() {
    return path.join(configDir(), 'config.json');
}

// Validate and normalize a config object. Only `transparency` (percent, 0-100)
// exists for now; anything else is ignored.
export function normalize(config) {
    const transparency = config?.transparency ?? DEFAULTS.transparency;
    if (!Number.isInteger(transparency) || transparency < 0 || transparency > 100)
        throw new Error(`transparency must be an integer between 0 and 100, got ${JSON.stringify(transparency)}`);
    return {transparency};
}

export function loadConfig(file = configPath()) {
    if (!fs.existsSync(file)) return {...DEFAULTS};
    return normalize(JSON.parse(fs.readFileSync(file, 'utf8')));
}

export function saveConfig(config, file = configPath()) {
    fs.mkdirSync(path.dirname(file), {recursive: true});
    fs.writeFileSync(file, `${JSON.stringify(normalize(config), null, 2)}\n`);
}
