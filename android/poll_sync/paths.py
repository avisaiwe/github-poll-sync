"""Filesystem layout. Single source of truth for where things live."""

from __future__ import annotations

import json
from pathlib import Path

# Repo root = android/.. (the github-poll-sync checkout itself).
PKG_DIR = Path(__file__).resolve().parent
ANDROID_DIR = PKG_DIR.parent
REPO_ROOT = ANDROID_DIR.parent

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
    """Resolve a config path relative to the repo root if not absolute."""
    p = Path(path_str)
    return p if p.is_absolute() else (REPO_ROOT / p).resolve()
