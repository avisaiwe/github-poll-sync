"""In-process burst-mode session. Owned by the tray.

Same model as Android:
  idle    -> sync_now() -> active (poll every N min, hard cap M min) -> expired
  active  -> stop()     -> expired

Implementation: a worker thread that wakes every pollIntervalMinutes and
re-syncs until the deadline elapses. threading.Event.wait() is used so
stop() can interrupt the sleep immediately.
"""

from __future__ import annotations

import threading
import time

from .git_sync import sync_all
from .log import log
from .paths import load_config, resolve


class _Session:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._expires_at: float = 0.0

    def is_active(self) -> bool:
        return (
            self._thread is not None
            and self._thread.is_alive()
            and time.time() < self._expires_at
        )

    def status(self) -> str:
        if not self.is_active():
            return "idle"
        remaining = int((self._expires_at - time.time()) // 60)
        return f"active, {remaining} min remaining"

    def sync_now(self) -> str:
        """Immediate sync, then (re)start a polling session."""
        cfg = load_config()
        log_file = resolve(cfg["logDir"]) / "sync.log"
        interval = int(cfg["session"]["pollIntervalMinutes"]) * 60
        max_min = int(cfg["session"]["maxDurationMinutes"])

        with self._lock:
            # If a session is already running, just reset the clock —
            # don't spawn a second worker thread.
            self._expires_at = time.time() + max_min * 60

            sync_all()
            log(log_file, f"session started, cap {max_min} min")

            if self._thread is not None and self._thread.is_alive():
                # Existing worker will pick up the new expires_at on its
                # next loop iteration.
                return f"sync done, session extended to {max_min} min"

            self._stop_event.clear()
            self._thread = threading.Thread(
                target=self._loop,
                args=(interval, max_min),
                name="poll-sync-session",
                daemon=True,
            )
            self._thread.start()
            return f"sync done, session active for {max_min} min"

    def stop(self) -> str:
        with self._lock:
            cfg = load_config()
            log_file = resolve(cfg["logDir"]) / "sync.log"
            self._expires_at = 0.0
            self._stop_event.set()
            log(log_file, "session stopped manually")
        return "stopped"

    def _loop(self, interval_sec: int, max_min: int) -> None:
        cfg = load_config()
        log_file = resolve(cfg["logDir"]) / "sync.log"
        try:
            while time.time() < self._expires_at:
                # Wait either for the interval or for an early stop.
                if self._stop_event.wait(timeout=interval_sec):
                    break
                if time.time() >= self._expires_at:
                    break
                try:
                    sync_all()
                except SystemExit as e:
                    log(log_file, f"scheduled sync errored: {e}")
                except Exception as e:
                    log(log_file, f"scheduled sync errored: {e!r}")
        finally:
            if not self._stop_event.is_set():
                log(
                    log_file,
                    f"session expired after {max_min} min, manual trigger required",
                )


session = _Session()
