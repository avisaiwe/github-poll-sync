#!/data/data/com.termux/files/usr/bin/sh
# One-shot Termux setup. Run from inside the repo:
#   sh android/install.sh
#
# Idempotent — safe to re-run.

set -eu

SELF="$(readlink -f "$0")"
ANDROID_DIR="$(dirname "$SELF")"
REPO_ROOT="$(cd "$ANDROID_DIR/.." && pwd)"
SHORTCUTS_DIR="$HOME/.shortcuts"

echo ">>> installing packages (python, git)"
pkg install -y python git

echo ">>> ensuring config.json exists"
if [ ! -f "$REPO_ROOT/config.json" ]; then
  cp "$REPO_ROOT/config.example.json" "$REPO_ROOT/config.json"
  chmod 600 "$REPO_ROOT/config.json"
  echo "    created $REPO_ROOT/config.json"
  echo "    EDIT IT NOW to set your PAT and list your repos."
else
  echo "    config.json already present, leaving alone"
fi

echo ">>> making widget scripts executable"
chmod +x "$ANDROID_DIR/widget/"*

echo ">>> wiring up Termux:Widget"
echo "    requires the Termux:Widget app installed from F-Droid"
mkdir -p "$SHORTCUTS_DIR"
for f in "$ANDROID_DIR/widget/"*; do
  name="$(basename "$f")"
  ln -sfv "$f" "$SHORTCUTS_DIR/$name"
done

# ---------------------------------------------------------------------------
# STUB: auto-start on boot via Termux:Boot.
# Uncomment the block below to install. Requires the Termux:Boot app from
# F-Droid; once installed, Termux runs anything in ~/.termux/boot/ on
# device boot. The script here starts the file server (not the session —
# sessions are always explicitly user-triggered, per the design).
# ---------------------------------------------------------------------------
# BOOT_DIR="$HOME/.termux/boot"
# mkdir -p "$BOOT_DIR"
# cat > "$BOOT_DIR/github-poll-sync-server" <<EOF
# #!/data/data/com.termux/files/usr/bin/sh
# termux-wake-lock
# cd "$ANDROID_DIR"
# python -m poll_sync.cli serve start
# EOF
# chmod +x "$BOOT_DIR/github-poll-sync-server"
# echo ">>> auto-start enabled (boot will start the file server)"

echo ">>> done"
echo
echo "Next steps:"
echo "  1. Edit $REPO_ROOT/config.json (set your PAT and repos)"
echo "  2. Add the Termux:Widget widget to your home screen"
echo "  3. Tap 'Sync Now' to do an initial sync + start a polling session"
echo "  4. Tap 'Start Server' to begin serving files for Violentmonkey"
