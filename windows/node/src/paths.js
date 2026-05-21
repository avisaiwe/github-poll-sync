// Filesystem layout. Mirrors windows/python/poll_sync/paths.py.
//
// REPO_ROOT is windows/node/.. = the github-poll-sync checkout.
// Config and state files live alongside (not under windows/node/), so
// every implementation shares the same on-disk layout.

import { readFileSync, existsSync } from 'node:fs';
import { dirname, isAbsolute, resolve as pathResolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));         // src/
const NODE_DIR = dirname(HERE);                                // windows/node/
export const REPO_ROOT = dirname(dirname(NODE_DIR));           // repo root

export const CONFIG_FILE      = pathResolve(REPO_ROOT, 'config.json');
export const SESSION_FILE     = pathResolve(REPO_ROOT, 'session.json');
export const SERVER_PID_FILE  = pathResolve(REPO_ROOT, 'server.pid');
export const POLLER_PID_FILE  = pathResolve(REPO_ROOT, 'poller.pid');

export function loadConfig() {
  if (!existsSync(CONFIG_FILE)) {
    console.error(`config.json not found at ${CONFIG_FILE}`);
    console.error('copy config.example.json to config.json and fill in your PAT.');
    process.exit(1);
  }
  return JSON.parse(readFileSync(CONFIG_FILE, 'utf8'));
}

export function resolveConfigPath(p) {
  return isAbsolute(p) ? p : pathResolve(REPO_ROOT, p);
}
