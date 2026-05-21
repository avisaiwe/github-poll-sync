// In-process burst-mode session. Mirrors python session.py.
//
// idle    -> syncNow() -> active (poll every N min, hard cap M min) -> expired
// active  -> stop()    -> expired
//
// Uses setTimeout chains instead of a worker thread — Node's single
// event loop is enough for this and avoids worker_threads boilerplate.

import { join } from 'node:path';

import { syncAll } from './gitSync.js';
import { log } from './log.js';
import { loadConfig, resolveConfigPath } from './paths.js';

let timer = null;
let expiresAt = 0; // epoch ms

export function isSessionActive() {
  return timer !== null && Date.now() < expiresAt;
}

export function sessionStatus() {
  if (!isSessionActive()) return 'idle';
  const remaining = Math.floor((expiresAt - Date.now()) / 60000);
  return `active, ${remaining} min remaining`;
}

async function _tick(intervalMs, maxMin) {
  const cfg = loadConfig();
  const logFile = join(resolveConfigPath(cfg.logDir), 'sync.log');

  if (Date.now() >= expiresAt) {
    timer = null;
    log(logFile, `session expired after ${maxMin} min, manual trigger required`);
    return;
  }

  try {
    await syncAll();
  } catch (e) {
    log(logFile, `scheduled sync errored: ${e.message || e}`);
  }

  if (Date.now() >= expiresAt) {
    timer = null;
    log(logFile, `session expired after ${maxMin} min, manual trigger required`);
    return;
  }

  timer = setTimeout(() => _tick(intervalMs, maxMin), intervalMs);
}

export async function syncNow() {
  const cfg = loadConfig();
  const logFile = join(resolveConfigPath(cfg.logDir), 'sync.log');
  const intervalMs = Number(cfg.session.pollIntervalMinutes) * 60 * 1000;
  const maxMin = Number(cfg.session.maxDurationMinutes);

  // Reset the clock whether or not a session was already running.
  expiresAt = Date.now() + maxMin * 60 * 1000;

  await syncAll();
  log(logFile, `session started, cap ${maxMin} min`);

  if (timer === null) {
    timer = setTimeout(() => _tick(intervalMs, maxMin), intervalMs);
    return `sync done, session active for ${maxMin} min`;
  }
  return `sync done, session extended to ${maxMin} min`;
}

export function stopSession() {
  const cfg = loadConfig();
  const logFile = join(resolveConfigPath(cfg.logDir), 'sync.log');
  expiresAt = 0;
  if (timer !== null) {
    clearTimeout(timer);
    timer = null;
  }
  log(logFile, 'session stopped manually');
  return 'stopped';
}
