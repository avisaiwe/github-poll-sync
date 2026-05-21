"""Sync each configured repo once. Mirrors android/poll_sync/git_sync.py.

Windows-specific note: subprocess uses CREATE_NO_WINDOW so the tray app
doesn't flash a console for every git invocation.
"""

from __future__ import annotations

import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from .log import log
from .paths import load_config, resolve

# Hide the console window git would otherwise pop up when called from tray.
_CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


def _run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
        creationflags=_CREATE_NO_WINDOW,
    )


def _is_dirty(repo: Path) -> bool:
    tracked = _run(["git", "status", "--porcelain"], cwd=repo).stdout
    return bool(tracked.strip())


def _head_sha(repo: Path) -> str:
    r = _run(["git", "rev-parse", "HEAD"], cwd=repo)
    return r.stdout.strip() if r.returncode == 0 else "none"


def sync_all() -> None:
    cfg = load_config()
    token = cfg.get("token", "")
    if not token or token == "github_pat_REPLACE_ME":
        raise SystemExit("config.json: token is not set")

    sync_root = resolve(cfg["syncRoot"])
    log_file = resolve(cfg["logDir"]) / "sync.log"
    sync_root.mkdir(parents=True, exist_ok=True)

    for entry in cfg["repos"]:
        owner = entry["owner"]
        name = entry["name"]
        branch = entry["branch"]
        target = sync_root / name
        url = f"https://{token}@github.com/{owner}/{name}.git"

        if not (target / ".git").exists():
            log(log_file, f"clone {owner}/{name} ({branch})")
            r = _run(["git", "clone", "--branch", branch, url, str(target)])
            if r.returncode != 0:
                log(log_file, f"clone FAILED for {owner}/{name}: {r.stderr.strip()}")
                continue
        else:
            old_sha = _head_sha(target)

            if _is_dirty(target):
                stash_msg = (
                    "poll-sync auto-stash "
                    + datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                )
                _run(
                    ["git", "stash", "push", "--include-untracked", "-m", stash_msg],
                    cwd=target,
                )
                log(log_file, f"stashed local changes in {name} ({stash_msg})")

            _run(["git", "remote", "set-url", "origin", url], cwd=target)

            fetch = _run(["git", "fetch", "--quiet", "origin", branch], cwd=target)
            if fetch.returncode != 0:
                log(log_file, f"fetch FAILED for {owner}/{name}: {fetch.stderr.strip()}")
                continue
            reset = _run(["git", "reset", "--hard", f"origin/{branch}"], cwd=target)
            if reset.returncode != 0:
                log(log_file, f"reset FAILED for {owner}/{name}: {reset.stderr.strip()}")
                continue

            # STUB: sparse-checkout. Future v2 — read entry.get("sparsePaths", []):
            #   _run(["git", "sparse-checkout", "init", "--cone"], cwd=target)
            #   _run(["git", "sparse-checkout", "set", *paths], cwd=target)

            new_sha = _head_sha(target)
            if old_sha == new_sha:
                log(log_file, f"{name}: up-to-date ({new_sha[:7]})")
            else:
                log(log_file, f"{name}: {old_sha[:7]} -> {new_sha[:7]}")

        time.sleep(1)

    log(log_file, "sync complete")
