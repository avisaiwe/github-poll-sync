"""Tiny append-only logger. UTC ISO timestamps, line-per-event."""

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
    # Also echo to stdout so widget shortcuts surface it in Termux's popup.
    print(line, end="")
