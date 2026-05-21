# github-poll-sync

Personal tool for the Violentmonkey "load script from URL" workflow when
the URL has to point at code from a **private** GitHub repo.

Each device pulls the repos to disk on demand, serves them over a tiny
local file server, and Violentmonkey fetches from `http://127.0.0.1:9889/...`.

Three implementations are shipped:

| Platform | Path | Stack | Entry |
| --- | --- | --- | --- |
| Android (Termux) | `android/` | Python 3 + Termux:Widget | tap a home-screen shortcut |
| Windows (Python) | `windows/python/` | Python 3 + pystray | `python -m poll_sync.tray` |
| Windows (Node) | `windows/node/` | Node 18+ + systray2 | `node src/tray.js` |

The two Windows implementations are intentional parallel reference code:
identical menu, identical log format, identical config — pick the one
whose runtime you'd rather have running idle.

---

## How it works

- **Sync**: `git fetch` + `git reset --hard origin/<branch>` per configured
  repo, sequential. Local edits are stashed (and **left** stashed —
  recover with `git stash pop`) so the mirror is always a clean,
  remote-equivalent checkout.
- **Session model** (burst polling): polling is OFF by default. The "Sync
  Now" action does an immediate sync **and** opens a session that re-syncs
  every `pollIntervalMinutes` (default 5) until `maxDurationMinutes`
  (default 60) elapses. After expiry, you must trigger again. "Stop
  Session" expires early.
- **File server**: binds to `127.0.0.1:9889` by default. Comment in
  `config.example.jsonc` shows how to expose on the LAN if you want.

---

## Setup

### 1. Mint a fine-grained Personal Access Token

GitHub → Settings → Developer settings → Personal access tokens → Fine-grained.

- Expiration: 90d–1y (your call; longer = less rotation churn)
- Repository access: **Only select repositories** → pick the ones you'll mirror
- Repository permissions → **Contents: Read-only**
- Save the token; you'll paste it into `config.json` below

### 2. Clone and configure

```bash
git clone https://github.com/<you>/github-poll-sync.git
cd github-poll-sync
cp config.example.json config.json
# Edit config.json: paste your PAT, list your repos.
chmod 600 config.json    # Unix-like systems
```

`config.json` is gitignored. `config.example.jsonc` is an annotated
reference — every option explained inline.

### 3. Pick your platform

#### Android (Termux)

Requires the [Termux](https://f-droid.org/en/packages/com.termux/) app
and the [Termux:Widget](https://f-droid.org/en/packages/com.termux.widget/)
add-on — both from F-Droid.

```sh
sh android/install.sh
```

That installs `python` and `git`, symlinks the widget scripts into
`~/.shortcuts/`, and creates `config.json` from the example if missing.
Then add the Termux:Widget widget to your home screen — you'll see:

- **Sync Now** — one immediate sync + opens a session
- **Stop Session** — expire the session early
- **Start Server** / **Stop Server**
- **Status** — session/server/last 20 log lines
- **Tail Log** — last 50 sync log lines

#### Windows (Python)

```powershell
cd windows\python
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m poll_sync.tray
```

A tray icon appears (green circle). Right-click for the menu. To launch
without a console window on each start, use `pythonw -m poll_sync.tray`.

To enable auto-start on login:

```powershell
.\setup-autostart.ps1            # dry run shows what would happen
.\setup-autostart.ps1 -Enable    # actually install
```

#### Windows (Node)

```powershell
cd windows\node
npm install
node src/tray.js
```

Same tray menu, same behavior. The `systray2` package vendors a small
native helper binary which it copies to a temp dir on first run — that's
expected.

```powershell
.\setup-autostart.ps1 -Enable
```

---

## Using it from Violentmonkey

Once the file server is running, set Violentmonkey to load a script from:

```
http://127.0.0.1:9889/<repo-name>/path/to/script.user.js
```

Iterate: edit the script in your private repo on GitHub (or push from
elsewhere) → tap **Sync Now** → Violentmonkey re-fetches → reload page.

---

## GitHub rate-limit notes

Polling uses `git fetch` over HTTPS, which is *not* subject to the REST
API's 5,000 req/hr limit. The 5-min poll / 60-min session default works
out to ~60 fetches/hour at most — comfortably under any practical
threshold. GitHub's own polling guidance is honored: authenticated,
sequential, capped runtime. Don't drop `pollIntervalMinutes` below ~1.

References:
- <https://docs.github.com/rest/guides/best-practices-for-using-the-rest-api>

---

## State files

These live next to `config.json` and are gitignored:

- `repos/<repo-name>/` — the actual mirrored working trees
- `logs/sync.log` — sync events (one line each, UTC ISO timestamps)
- `logs/server.log` — file server request log
- `session.json` — current session's `startedAt` / `expiresAt` (Android only; Windows tracks in-process)
- `*.pid` — PIDs of background workers (Android only)

---

## Future work (flagged in code)

- **Sparse-checkout per repo**: `sparsePaths: []` is already parsed from
  config and ignored. To enable, see the stub comments in each
  implementation's `git_sync` / `gitSync`.
- **Conditional REST poll before git fetch**: ETag-based 304 check
  against `/repos/{owner}/{repo}/commits/{branch}` so most polls don't
  even run `git fetch`. Worth adding if rate-limit ever becomes a concern.
- **Boot/login auto-start**: scripts present (`setup-autostart.ps1`,
  commented block in `android/install.sh`); guarded by explicit
  opt-in flags.
