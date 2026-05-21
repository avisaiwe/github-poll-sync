"""Background poll loop. Spawned detached by session.sync_now().

Runs in its own process. Wakes every pollIntervalMinutes, re-syncs, and
exits when the session expires. Not intended to be invoked by hand.
"""

from __future__ import annotations

import time

from .git_sync import sync_all
from .log import log
from .paths import POLLER_PID_FILE, load_config, resolve
from .session import _clear_session, session_active


def main() -> None:
    cfg = load_config()
    interval = int(cfg["session"]["pollIntervalMinutes"]) * 60
    max_min = int(cfg["session"]["maxDurationMinutes"])
    log_file = resolve(cfg["logDir"]) / "sync.log"

    try:
        while session_active():
            time.sleep(interval)
            if not session_active():
                break
            try:
                sync_all()
            except SystemExit as e:
                log(log_file, f"scheduled sync errored: {e}")
            except Exception as e:
                log(log_file, f"scheduled sync errored: {e!r}")
    finally:
        log(log_file, f"session expired after {max_min} min, manual trigger required")
        _clear_session()
        POLLER_PID_FILE.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
