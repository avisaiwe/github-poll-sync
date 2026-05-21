// Headless CLI. The tray is the primary entry; this is for testing or
// scheduled-task style use.
//
// node src/cli.js sync
// node src/cli.js tail [N]

import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

import { syncAll } from './gitSync.js';
import { loadConfig, resolveConfigPath } from './paths.js';

function tail(n) {
  const cfg = loadConfig();
  const logFile = join(resolveConfigPath(cfg.logDir), 'sync.log');
  if (!existsSync(logFile)) { console.log('(no log yet)'); return; }
  const lines = readFileSync(logFile, 'utf8').split('\n');
  // Last n non-empty lines.
  const slice = lines.filter(Boolean).slice(-n);
  process.stdout.write(slice.join('\n') + '\n');
}

const [, , cmd, ...rest] = process.argv;

switch (cmd) {
  case 'sync':
    await syncAll();
    break;
  case 'tail':
    tail(rest[0] ? Number(rest[0]) : 20);
    break;
  case 'tray':
    await import('./tray.js');
    break;
  default:
    console.error('usage: node src/cli.js {sync|tail [N]|tray}');
    process.exit(2);
}
