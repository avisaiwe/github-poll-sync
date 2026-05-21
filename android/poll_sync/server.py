"""File server lifecycle. Serves syncRoot on host:port from config.

Uses python -m http.server in a detached subprocess so it survives the
calling shortcut exiting. PID lives in server.pid.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
from pathlib import Path

from .log import log
from .paths import SERVER_PID_FILE, load_config, resolve


def _is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _read_pid() -> int | None:
    if not SERVER_PID_FILE.exists():
        return None
    try:
        return int(SERVER_PID_FILE.read_text().strip())
    except ValueError:
        return None


def start() -> None:
    cfg = load_config()
    sync_root = resolve(cfg["syncRoot"])
    log_file = resolve(cfg["logDir"]) / "server.log"
    sync_log = resolve(cfg["logDir"]) / "sync.log"
    host = cfg["server"]["host"]
    port = int(cfg["server"]["port"])

    pid = _read_pid()
    if pid and _is_alive(pid):
        print(f"server already running (pid {pid}) on {host}:{port}")
        return

    sync_root.mkdir(parents=True, exist_ok=True)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    out = open(log_file, "a")
    proc = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", host],
        cwd=str(sync_root),
        stdout=out,
        stderr=out,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
    )
    SERVER_PID_FILE.write_text(str(proc.pid))
    log(
        sync_log,
        f"server started (pid {proc.pid}) on http://{host}:{port} serving {sync_root}",
    )


def stop() -> None:
    cfg = load_config()
    sync_log = resolve(cfg["logDir"]) / "sync.log"
    pid = _read_pid()
    if pid and _is_alive(pid):
        try:
            os.kill(pid, signal.SIGTERM)
            log(sync_log, f"server stopped (pid {pid})")
        except OSError:
            pass
    else:
        print("server not running")
    SERVER_PID_FILE.unlink(missing_ok=True)


def status() -> str:
    cfg = load_config()
    host = cfg["server"]["host"]
    port = cfg["server"]["port"]
    pid = _read_pid()
    if pid and _is_alive(pid):
        return f"running (pid {pid}) on http://{host}:{port}"
    return "stopped"


def restart() -> None:
    stop()
    start()
