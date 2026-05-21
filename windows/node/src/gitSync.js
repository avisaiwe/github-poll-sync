// Sync each configured repo once. Mirrors python git_sync.py.
//
// Uses child_process.spawnSync (sequential, simple). Hides the console
// window on Windows by spawning with windowsHide: true so the tray
// process doesn't flash a black box per git invocation.

import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';

import { log } from './log.js';
import { loadConfig, resolveConfigPath } from './paths.js';

function run(cmd, args, cwd) {
  return spawnSync(cmd, args, {
    cwd,
    encoding: 'utf8',
    windowsHide: true,
  });
}

function isDirty(repo) {
  const r = run('git', ['status', '--porcelain'], repo);
  return (r.stdout || '').trim().length > 0;
}

function headSha(repo) {
  const r = run('git', ['rev-parse', 'HEAD'], repo);
  return r.status === 0 ? r.stdout.trim() : 'none';
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export async function syncAll() {
  const cfg = loadConfig();
  const token = cfg.token || '';
  if (!token || token === 'github_pat_REPLACE_ME') {
    throw new Error('config.json: token is not set');
  }

  const syncRoot = resolveConfigPath(cfg.syncRoot);
  const logFile = join(resolveConfigPath(cfg.logDir), 'sync.log');
  mkdirSync(syncRoot, { recursive: true });

  for (const entry of cfg.repos) {
    const { owner, name, branch } = entry;
    const target = join(syncRoot, name);
    const url = `https://${token}@github.com/${owner}/${name}.git`;

    if (!existsSync(join(target, '.git'))) {
      log(logFile, `clone ${owner}/${name} (${branch})`);
      const r = run('git', ['clone', '--branch', branch, url, target]);
      if (r.status !== 0) {
        log(logFile, `clone FAILED for ${owner}/${name}: ${(r.stderr || '').trim()}`);
        continue;
      }
    } else {
      const oldSha = headSha(target);

      if (isDirty(target)) {
        const stashMsg = `poll-sync auto-stash ${new Date().toISOString().replace(/\.\d+Z$/, 'Z')}`;
        run('git', ['stash', 'push', '--include-untracked', '-m', stashMsg], target);
        log(logFile, `stashed local changes in ${name} (${stashMsg})`);
      }

      run('git', ['remote', 'set-url', 'origin', url], target);

      const fetch = run('git', ['fetch', '--quiet', 'origin', branch], target);
      if (fetch.status !== 0) {
        log(logFile, `fetch FAILED for ${owner}/${name}: ${(fetch.stderr || '').trim()}`);
        continue;
      }
      const reset = run('git', ['reset', '--hard', `origin/${branch}`], target);
      if (reset.status !== 0) {
        log(logFile, `reset FAILED for ${owner}/${name}: ${(reset.stderr || '').trim()}`);
        continue;
      }

      // STUB: sparse-checkout. Future v2 — read entry.sparsePaths ?? []:
      //   run('git', ['sparse-checkout', 'init', '--cone'], target);
      //   run('git', ['sparse-checkout', 'set', ...paths], target);

      const newSha = headSha(target);
      if (oldSha === newSha) {
        log(logFile, `${name}: up-to-date (${newSha.slice(0, 7)})`);
      } else {
        log(logFile, `${name}: ${oldSha.slice(0, 7)} -> ${newSha.slice(0, 7)}`);
      }
    }

    await sleep(1000);
  }

  log(logFile, 'sync complete');
}
