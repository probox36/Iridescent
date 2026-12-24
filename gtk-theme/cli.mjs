// Core commands. Each is a plain function so the future GUI can call the same
// logic by spawning the CLI (the core stays the single source of truth).

import fs from 'node:fs';
import {loadConfig, saveConfig, configPath} from './config.mjs';
import {resolvePalette, defaultEntry} from './source.mjs';
import {makeTransparentStyles} from './transparency.mjs';
import {setImport, writeStylesheet, clearStylesheet, stylesheetPath, gtkCssPath} from './install.mjs';
import {setFlatpakAccess, flatpakAvailable, flatpakPaths, GRANT} from './flatpak.mjs';

// Nudge running apps to re-read the stylesheet; kept separate from apply, so
// rendering never changes system settings on its own.
export {refresh} from './refresh.mjs';

const HEADER = '/* Iridescence transparency — generated. Do not edit by hand. */\n';

function flatpakStep(enabled, log) {
    const paths = flatpakPaths();
    if (!flatpakAvailable() && !fs.existsSync(paths.override)) {
        log('flatpak: not installed; skipped');
        return;
    }
    try {
        setFlatpakAccess({enabled, overrideFile: paths.override, stateFile: paths.state});
        log(`flatpak: ${enabled ? `granted ${GRANT}` : 'permissions removed'}`);
    } catch (error) {
        log(`flatpak: ${error.message}`);
    }
}

export function apply({log = console.log} = {}) {
    const config = loadConfig();
    const {palette, found} = resolvePalette();
    const opacity = 100 - config.transparency;
    writeStylesheet(HEADER + makeTransparentStyles(palette, opacity));
    setImport(true);
    log(`transparency: ${config.transparency}%  →  ${stylesheetPath()}`);
    log(`palette:      ${found ? 'user tint (injected via gtk.css)' : 'bundled fallback'}`);
    flatpakStep(true, log);
    return config;
}

export function disable({log = console.log} = {}) {
    clearStylesheet();
    setImport(false);
    log(`disabled: import removed from ${gtkCssPath()}`);
    flatpakStep(false, log);
}

export function set(values, {log = console.log} = {}) {
    if (!('transparency' in values))
        throw new Error('Usage: set transparency <0-100>');
    const config = {...loadConfig(), ...values};
    saveConfig(config);
    log(`transparency = ${config.transparency}%  (run "apply" to take effect)`);
    return config;
}

export function status({log = console.log} = {}) {
    const config = loadConfig();
    const installed = fs.existsSync(stylesheetPath());
    log(`config:       ${configPath()}`);
    log(`transparency: ${config.transparency}%`);
    log(`installed:    ${installed ? stylesheetPath() : 'no'}`);
    log(`flatpak:      ${flatpakAvailable() ? 'available' : 'not installed'}`);
    log(`source:       ${defaultEntry()}`);
}
