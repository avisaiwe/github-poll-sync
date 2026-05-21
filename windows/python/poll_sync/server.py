"""In-process threaded file server. Owned by the tray.

Uses http.server.ThreadingHTTPServer; runs serve_forever() on a daemon
thread so the tray can start/stop it without restarting the app.
Request log lines go to logs/server.log via a custom log_message.
"""

from __future__ import annotations

import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .log import log
from .paths import load_config, resolve


class _FileServer:
    def __init__(self) -> None:
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    def is_running(self) -> bool:
        return self._httpd is not None and self._thread is not None and self._thread.is_alive()

    def start(self) -> str:
        with self._lock:
            if self.is_running():
                cfg = load_config()
                return f"already running on http://{cfg['server']['host']}:{cfg['server']['port']}"

            cfg = load_config()
            sync_root = resolve(cfg["syncRoot"])
            sync_root.mkdir(parents=True, exist_ok=True)
            server_log = resolve(cfg["logDir"]) / "server.log"
            sync_log = resolve(cfg["logDir"]) / "sync.log"
            host = cfg["server"]["host"]
            port = int(cfg["server"]["port"])

            handler_cls = _make_handler(sync_root, server_log)
            self._httpd = ThreadingHTTPServer((host, port), handler_cls)
            self._thread = threading.Thread(
                target=self._httpd.serve_forever, name="poll-sync-http", daemon=True
            )
            self._thread.start()
            log(sync_log, f"server started on http://{host}:{port} serving {sync_root}")
            return f"started on http://{host}:{port}"

    def stop(self) -> str:
        with self._lock:
            if not self.is_running():
                return "not running"
            cfg = load_config()
            sync_log = resolve(cfg["logDir"]) / "sync.log"
            assert self._httpd is not None
            self._httpd.shutdown()
            self._httpd.server_close()
            self._httpd = None
            self._thread = None
            log(sync_log, "server stopped")
            return "stopped"

    def status(self) -> str:
        if not self.is_running():
            return "stopped"
        cfg = load_config()
        return f"running on http://{cfg['server']['host']}:{cfg['server']['port']}"


def _make_handler(sync_root: Path, log_path: Path) -> type:
    """Build a SimpleHTTPRequestHandler subclass rooted at sync_root."""

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(sync_root), **kwargs)

        # SimpleHTTPRequestHandler.log_message goes to stderr; redirect it
        # to our request log file.
        def log_message(self, format: str, *args) -> None:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open("a") as fh:
                fh.write(f"{self.log_date_time_string()} {self.address_string()} "
                         f"{format % args}\n")

    return Handler


# Module-level singleton — the tray imports this.
file_server = _FileServer()
