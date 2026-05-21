// In-process HTTP file server. Owned by the tray.
// Uses Node's built-in http module — no express needed for serving static files.

import { createReadStream, existsSync, readdirSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { extname, join, normalize, resolve as pathResolve, sep } from 'node:path';

import { log } from './log.js';
import { loadConfig, resolveConfigPath } from './paths.js';

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.htm':  'text/html; charset=utf-8',
  '.css':  'text/css; charset=utf-8',
  '.js':   'application/javascript; charset=utf-8',
  '.mjs':  'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.user.js': 'application/javascript; charset=utf-8',
  '.png':  'image/png',
  '.jpg':  'image/jpeg',
  '.svg':  'image/svg+xml',
  '.txt':  'text/plain; charset=utf-8',
};

function contentType(filePath) {
  if (filePath.endsWith('.user.js')) return MIME['.user.js'];
  return MIME[extname(filePath).toLowerCase()] || 'application/octet-stream';
}

let server = null;
let bound = null; // { host, port }

export function serverStatus() {
  if (!server || !bound) return 'stopped';
  return `running on http://${bound.host}:${bound.port}`;
}

export function isServerRunning() {
  return server !== null;
}

export function startServer() {
  if (server) return `already ${serverStatus()}`;

  const cfg = loadConfig();
  const syncRoot = pathResolve(resolveConfigPath(cfg.syncRoot));
  const serverLog = join(resolveConfigPath(cfg.logDir), 'server.log');
  const syncLog   = join(resolveConfigPath(cfg.logDir), 'sync.log');
  const host = cfg.server.host;
  const port = Number(cfg.server.port);

  server = createServer((req, res) => {
    const remote = req.socket.remoteAddress || '-';
    let status = 200;
    try {
      const reqPath = decodeURIComponent((req.url || '/').split('?')[0]);
      // Resolve against syncRoot and re-check the result starts with
      // syncRoot — defense against ../ path traversal.
      const candidate = pathResolve(syncRoot, '.' + normalize(reqPath));
      if (!(candidate === syncRoot || candidate.startsWith(syncRoot + sep))) {
        status = 403; res.writeHead(403); res.end('forbidden'); return;
      }
      if (!existsSync(candidate)) {
        status = 404; res.writeHead(404); res.end('not found'); return;
      }
      const st = statSync(candidate);
      if (st.isDirectory()) {
        // Minimal directory listing so you can eyeball what's served.
        status = 200;
        res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
        const entries = readdirSync(candidate);
        res.end(`<pre>${entries.map((e) => `<a href="${e}">${e}</a>`).join('\n')}</pre>`);
        return;
      }
      res.writeHead(200, { 'Content-Type': contentType(candidate) });
      createReadStream(candidate).pipe(res);
    } catch (e) {
      status = 500;
      res.writeHead(500); res.end('error');
    } finally {
      // Request log line, written synchronously so order is preserved.
      log(serverLog, `${remote} ${req.method} ${req.url} -> ${status}`);
    }
  });

  return new Promise((resolve, reject) => {
    server.once('error', (err) => {
      server = null;
      reject(err);
    });
    server.listen(port, host, () => {
      bound = { host, port };
      log(syncLog, `server started on http://${host}:${port} serving ${syncRoot}`);
      resolve(`started on http://${host}:${port}`);
    });
  });
}

export function stopServer() {
  if (!server) return 'not running';
  const cfg = loadConfig();
  const syncLog = join(resolveConfigPath(cfg.logDir), 'sync.log');
  return new Promise((resolve) => {
    server.close(() => {
      server = null;
      bound = null;
      log(syncLog, 'server stopped');
      resolve('stopped');
    });
  });
}
