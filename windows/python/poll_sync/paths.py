"""Filesystem layout. Mirrors android/poll_sync/paths.py.

Repo root is windows/python/.. = the github-poll-sync checkout. State
files (config.json, session.json, *.pid, logs/) live alongside the
config, not under windows/python/, so the Android and Windows installs
can share the exact same layout if you ever sync the whole repo across
both devices.
"""

from __future__ import annotations

import json
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent
WIN_PY_DIR = PKG_DIR.parent
REPO_ROOT = WIN_PY_DIR.parent.parent

CONFIG_FILE = REPO_ROOT / "config.json"
SESSION_FILE = REPO_ROOT / "session.json"
SERVER_PID_FILE = REPO_ROOT / "server.pid"
POLLER_PID_FILE = REPO_ROOT / "poller.pid"


def load_config() -> dict:
    if not CONFIG_FILE.exists():
        raise SystemExit(
            f"config.json not found at {CONFIG_FILE}\n"
            f"copy config.example.json to config.json and fill in your PAT."
        )
    with CONFIG_FILE.open() as fh:
        return json.load(fh)


def resolve(path_str: str) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else (REPO_ROOT / p).resolve()
