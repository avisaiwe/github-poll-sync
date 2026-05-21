"""CLI entry point. Used directly and by the Termux:Widget shortcuts.

Usage:
  python -m poll_sync.cli sync
  python -m poll_sync.cli session start | stop | status
  python -m poll_sync.cli serve   start | stop | restart | status
  python -m poll_sync.cli status
  python -m poll_sync.cli tail [N]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import server, session
from .git_sync import sync_all
from .paths import load_config, resolve


def _tail(lines: int) -> None:
    cfg = load_config()
    log_file = resolve(cfg["logDir"]) / "sync.log"
    if not log_file.exists():
        print("(no log yet)")
        return
    with log_file.open() as fh:
        # Small log files — readlines is fine.
        for line in fh.readlines()[-lines:]:
            print(line, end="")


def _status() -> None:
    print("=== session ===")
    print(session.session_status())
    print()
    print("=== server ===")
    print(server.status())
    print()
    print("=== last 20 sync log lines ===")
    _tail(20)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="poll-sync")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("sync", help="one-shot sync of every configured repo")

    sess = sub.add_parser("session", help="manage the burst-mode sync session")
    sess.add_argument("action", choices=["start", "stop", "status"])

    srv = sub.add_parser("serve", help="manage the local file server")
    srv.add_argument("action", choices=["start", "stop", "restart", "status"])

    sub.add_parser("status", help="overview of session, server, recent log")

    tail = sub.add_parser("tail", help="print last N sync log lines")
    tail.add_argument("n", type=int, nargs="?", default=20)

    args = parser.parse_args(argv)

    if args.cmd == "sync":
        sync_all()
    elif args.cmd == "session":
        if args.action == "start":
            session.sync_now()
        elif args.action == "stop":
            session.stop()
        else:
            print(session.session_status())
    elif args.cmd == "serve":
        if args.action == "start":
            server.start()
        elif args.action == "stop":
            server.stop()
        elif args.action == "restart":
            server.restart()
        else:
            print(server.status())
    elif args.cmd == "status":
        _status()
    elif args.cmd == "tail":
        _tail(args.n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
