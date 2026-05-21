"""System-tray entry point. Run with `python -m poll_sync.tray`.

Menu:
  Sync Now           — immediate sync + start/extend the polling session
  Stop Session       — expire the polling session early
  Start Server       — launch the local file server thread
  Stop Server        — stop it
  Open Sync Folder   — open the syncRoot in Explorer
  Show Logs          — open logs/sync.log in the default editor
  Status             — popup with session/server state
  Quit               — exit (stops everything cleanly)
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
from pathlib import Path

import pystray
from PIL import Image, ImageDraw

from .paths import load_config, resolve
from .server import file_server
from .session import session


def _icon_image() -> Image.Image:
    """Generate a tiny 64x64 icon at runtime — avoids shipping an asset."""
    img = Image.new("RGB", (64, 64), (30, 30, 30))
    d = ImageDraw.Draw(img)
    d.ellipse((8, 8, 56, 56), fill=(70, 160, 100))
    d.ellipse((22, 22, 42, 42), fill=(30, 30, 30))
    return img


def _open_path(path: Path) -> None:
    if sys.platform == "win32":
        os.startfile(path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def _notify(icon: pystray.Icon, title: str, body: str) -> None:
    # pystray's notify is best-effort and silently no-ops on platforms
    # without backend support. Use a try/except to keep the tray alive.
    try:
        icon.notify(body, title)
    except Exception:
        pass


def _on_sync_now(icon: pystray.Icon, _item) -> None:
    # Run on a worker thread so the menu doesn't block during sync.
    def worker() -> None:
        try:
            msg = session.sync_now()
            _notify(icon, "poll-sync", msg)
        except SystemExit as e:
            _notify(icon, "poll-sync error", str(e))
        except Exception as e:
            _notify(icon, "poll-sync error", repr(e))

    threading.Thread(target=worker, daemon=True).start()


def _on_stop_session(icon: pystray.Icon, _item) -> None:
    _notify(icon, "poll-sync", session.stop())


def _on_start_server(icon: pystray.Icon, _item) -> None:
    _notify(icon, "poll-sync", "server " + file_server.start())


def _on_stop_server(icon: pystray.Icon, _item) -> None:
    _notify(icon, "poll-sync", "server " + file_server.stop())


def _on_open_folder(_icon, _item) -> None:
    cfg = load_config()
    sync_root = resolve(cfg["syncRoot"])
    sync_root.mkdir(parents=True, exist_ok=True)
    _open_path(sync_root)


def _on_show_logs(_icon, _item) -> None:
    cfg = load_config()
    log_file = resolve(cfg["logDir"]) / "sync.log"
    log_file.parent.mkdir(parents=True, exist_ok=True)
    log_file.touch(exist_ok=True)
    _open_path(log_file)


def _on_status(icon: pystray.Icon, _item) -> None:
    _notify(
        icon,
        "poll-sync status",
        f"session: {session.status()}\nserver: {file_server.status()}",
    )


def _on_quit(icon: pystray.Icon, _item) -> None:
    if session.is_active():
        session.stop()
    if file_server.is_running():
        file_server.stop()
    icon.stop()


def main() -> int:
    # Fail fast if config is missing so the user sees a real error
    # instead of a silently broken tray icon.
    load_config()

    menu = pystray.Menu(
        pystray.MenuItem("Sync Now", _on_sync_now, default=True),
        pystray.MenuItem("Stop Session", _on_stop_session),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Start Server", _on_start_server),
        pystray.MenuItem("Stop Server", _on_stop_server),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Open Sync Folder", _on_open_folder),
        pystray.MenuItem("Show Logs", _on_show_logs),
        pystray.MenuItem("Status", _on_status),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Quit", _on_quit),
    )

    icon = pystray.Icon("github-poll-sync", _icon_image(), "github-poll-sync", menu)
    icon.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
