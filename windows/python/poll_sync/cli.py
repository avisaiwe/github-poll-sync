"""Headless CLI. The tray is the primary entry; this is for testing,
scheduled tasks, or anyone who doesn't want a tray icon."""

from __future__ import annotations

import argparse
import sys

from .git_sync import sync_all
from .paths import load_config, resolve


def _tail(lines: int) -> None:
    cfg = load_config()
    log_file = resolve(cfg["logDir"]) / "sync.log"
    if not log_file.exists():
        print("(no log yet)")
        return
    with log_file.open() as fh:
        for line in fh.readlines()[-lines:]:
            print(line, end="")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poll-sync")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sync", help="one-shot sync of every configured repo")
    sub.add_parser("tray", help="launch the system-tray app (recommended)")
    tail = sub.add_parser("tail", help="print last N sync log lines")
    tail.add_argument("n", type=int, nargs="?", default=20)

    args = parser.parse_args(argv)

    if args.cmd == "sync":
        sync_all()
    elif args.cmd == "tray":
        from .tray import main as tray_main
        return tray_main()
    elif args.cmd == "tail":
        _tail(args.n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
