// System-tray entry point. `node src/tray.js` or `npm run tray`.
//
// Menu mirrors the Python version:
//   Sync Now | Stop Session | Start Server | Stop Server |
//   Open Sync Folder | Show Logs | Status | Quit
//
// systray2 communicates with a tiny native helper binary over stdio; the
// menu/items are declared as JSON.

import { spawn } from 'node:child_process';
import { existsSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';

import SysTray from 'systray2';

import { isServerRunning, serverStatus, startServer, stopServer } from './server.js';
import { isSessionActive, sessionStatus, stopSession, syncNow } from './session.js';
import { loadConfig, resolveConfigPath } from './paths.js';

// Tiny 16x16 PNG (green circle on dark bg), base64. Inlined to avoid
// shipping a binary asset.
const ICON_B64 =
  'iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAYAAAAf8/9hAAAAUUlEQVR4nGNgGAW' +
  'jYBSMghHAyMDAwMDAyMDw//9/+v8MDAz/GBgY/jMwMHxgYGD4yMDAwMRAJBgFo' +
  '2AUjIIRAEbBKBgFo2AUjAIAAGJUC6CkbZ9aAAAAAElFTkSuQmCC';

function openPath(p) {
  if (process.platform === 'win32') {
    spawn('cmd', ['/c', 'start', '', p], { detached: true, stdio: 'ignore' }).unref();
  } else if (process.platform === 'darwin') {
    spawn('open', [p], { detached: true, stdio: 'ignore' }).unref();
  } else {
    spawn('xdg-open', [p], { detached: true, stdio: 'ignore' }).unref();
  }
}

function notify(title, body) {
  // systray2 has no native notification API; fall back to logging so the
  // message lands in the console window and the sync log.
  console.log(`[${title}] ${body}`);
}

const items = {
  syncNow:     { title: 'Sync Now',         tooltip: '', checked: false, enabled: true },
  stopSession: { title: 'Stop Session',     tooltip: '', checked: false, enabled: true },
  sep1:        SysTray.separator,
  startServer: { title: 'Start Server',     tooltip: '', checked: false, enabled: true },
  stopServer:  { title: 'Stop Server',      tooltip: '', checked: false, enabled: true },
  sep2:        SysTray.separator,
  openFolder:  { title: 'Open Sync Folder', tooltip: '', checked: false, enabled: true },
  showLogs:    { title: 'Show Logs',        tooltip: '', checked: false, enabled: true },
  status:      { title: 'Status',           tooltip: '', checked: false, enabled: true },
  sep3:        SysTray.separator,
  quit:        { title: 'Quit',             tooltip: '', checked: false, enabled: true },
};

async function main() {
  // Fail fast if config is missing.
  loadConfig();

  const systray = new SysTray({
    menu: {
      icon: ICON_B64,
      isTemplateIcon: false,
      title: 'github-poll-sync',
      tooltip: 'github-poll-sync',
      items: Object.values(items),
    },
    debug: false,
    copyDir: true,
  });

  systray.onClick(async (action) => {
    const t = action.item.title;
    try {
      if (t === items.syncNow.title) {
        notify('poll-sync', await syncNow());
      } else if (t === items.stopSession.title) {
        notify('poll-sync', stopSession());
      } else if (t === items.startServer.title) {
        notify('poll-sync', 'server ' + await startServer());
      } else if (t === items.stopServer.title) {
        notify('poll-sync', 'server ' + await stopServer());
      } else if (t === items.openFolder.title) {
        const cfg = loadConfig();
        const dir = resolveConfigPath(cfg.syncRoot);
        mkdirSync(dir, { recursive: true });
        openPath(dir);
      } else if (t === items.showLogs.title) {
        const cfg = loadConfig();
        const logFile = join(resolveConfigPath(cfg.logDir), 'sync.log');
        mkdirSync(dirname(logFile), { recursive: true });
        if (!existsSync(logFile)) {
          // Create empty file so the editor has something to open.
          await (await import('node:fs/promises')).writeFile(logFile, '');
        }
        openPath(logFile);
      } else if (t === items.status.title) {
        notify('poll-sync status', `session: ${sessionStatus()}\nserver: ${serverStatus()}`);
      } else if (t === items.quit.title) {
        if (isSessionActive()) stopSession();
        if (isServerRunning()) await stopServer();
        systray.kill(false);
      }
    } catch (e) {
      notify('poll-sync error', e.message || String(e));
    }
  });

  systray.onExit(() => {
    process.exit(0);
  });
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
