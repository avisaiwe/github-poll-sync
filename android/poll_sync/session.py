"""Burst-mode session lifecycle.

States:
  idle    -> sync_now() -> active (poll every N min, hard cap M min) -> expired
  active  -> stop()     -> expired

Active state is persisted to session.json so a process restart resumes
correctly. The poller is a detached subprocess; its PID lives in poller.pid.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from .git_sync import sync_all
from .log import log
from .paths import POLLER_PID_FILE, SESSION_FILE, load_config, resolve


def _is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False
    except OSError:
        return False


def _read_pidfile(path: Path) -> int | None:
    if not path.exists():
        return None
    try:
        return int(path.read_text().strip())
    except ValueError:
        return None


def session_active() -> bool:
    if not SESSION_FILE.exists():
        return False
    try:
        data = json.loads(SESSION_FILE.read_text())
    except (json.JSONDecodeError, OSError):
        return False
    return int(data.get("expiresAt", 0)) > int(time.time())


def session_status() -> str:
    if not session_active():
        return "idle"
    data = json.loads(SESSION_FILE.read_text())
    remaining = (int(data["expiresAt"]) - int(time.time())) // 60
    return f"active, {remaining} min remaining"


def _write_session(max_minutes: int) -> None:
    now = int(time.time())
    SESSION_FILE.write_text(
        json.dumps({"startedAt": now, "expiresAt": now + max_minutes * 60})
    )


def _clear_session() -> None:
    SESSION_FILE.unlink(missing_ok=True)


def _stop_poller(log_file: Path) -> None:
    pid = _read_pidfile(POLLER_PID_FILE)
    if pid and _is_alive(pid):
        try:
            os.kill(pid, signal.SIGTERM)
            log(log_file, f"poller stopped (pid {pid})")
        except OSError:
            pass
    POLLER_PID_FILE.unlink(missing_ok=True)


def _start_poller(log_file: Path) -> None:
    pid = _read_pidfile(POLLER_PID_FILE)
    if pid and _is_alive(pid):
        log(log_file, f"poller already running (pid {pid})")
        return

    # Detach a child that runs `python -m poll_sync._poll_loop`.
    # nohup-equivalent: setsid + redirect stdio to the log file.
    out = open(log_file, "a")
    proc = subprocess.Popen(
        [sys.executable, "-m", "poll_sync._poll_loop"],
        cwd=str(Path(__file__).resolve().parent.parent),
        stdout=out,
        stderr=out,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
    )
    POLLER_PID_FILE.write_text(str(proc.pid))
    cfg = load_config()
    log(
        log_file,
        f"poller started (pid {proc.pid}), interval "
        f"{cfg['session']['pollIntervalMinutes']} min, "
        f"cap {cfg['session']['maxDurationMinutes']} min",
    )


def sync_now() -> None:
    cfg = load_config()
    log_file = resolve(cfg["logDir"]) / "sync.log"

    _write_session(cfg["session"]["maxDurationMinutes"])
    log(log_file, f"session started, cap {cfg['session']['maxDurationMinutes']} min")
    sync_all()
    _start_poller(log_file)


def stop() -> None:
    cfg = load_config()
    log_file = resolve(cfg["logDir"]) / "sync.log"
    _clear_session()
    _stop_poller(log_file)
    log(log_file, "session stopped manually")
