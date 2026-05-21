// Append-only logger. Matches the Python implementations' format exactly.

import { appendFileSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';

function ts() {
  return new Date().toISOString().replace(/\.\d+Z$/, 'Z');
}

export function log(logFile, message) {
  mkdirSync(dirname(logFile), { recursive: true });
  const line = `${ts()} ${message}\n`;
  appendFileSync(logFile, line);
  process.stdout.write(line);
}
