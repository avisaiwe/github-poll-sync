"""Append-only logger. Identical to android/poll_sync/log.py — same format."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path


def _ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def log(log_file: Path, message: str) -> None:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    line = f"{_ts()} {message}\n"
    with log_file.open("a") as fh:
        fh.write(line)
    print(line, end="")
