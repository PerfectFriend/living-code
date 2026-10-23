# Linux: headless Chromium for agents over CDP

Chromium is the automation target for agent tasks on this machine (CDP port
9222). Installed as a **snap**, which is the cheapest install and — verified
here — does expose the debug port, so the sandbox is not an obstacle to CDP.

## Install

```bash
pkexec snap install chromium
```

Poll for the terminal state, not for the row disappearing. `snap changes` keeps
the task listed while it runs, and a naive "is the row gone" check reads
absence as success while the download is still running:

```bash
for i in $(seq 1 24); do
  st=$(snap changes 2>/dev/null | awk '$NF ~ /chromium/ {print $4}')
  [ "$st" = "Done" ] && break
  case "$st" in Error|Undo) echo "failed: $st"; break ;; esac
  sleep 12
done
snap list | grep -i chromium     # authoritative confirmation
```

## The profile path is mandatory, not cosmetic

A snap can only write inside its own tree. Pointing `--user-data-dir` at
`~/.agent-browser/profiles/...` aborts before the port ever opens:

```
Failed to create .../SingletonLock: Permission denied (13)
Failed to create a ProcessSingleton for your profile directory. Aborting now
to avoid profile corruption.
```

Use the snap-visible path:

```
P="$HOME/snap/chromium/common/agent-profile"
```

## Launch

```bash
/snap/bin/chromium --headless=new --remote-debugging-port=9222 \
  --user-data-dir="$HOME/snap/chromium/common/agent-profile" \
  --remote-allow-origins='*'
```

- `--remote-allow-origins='*'` is required on Chromium >= 111; without it the
  WebSocket handshake is rejected with 403 even though `/json/version` answers.
- Verify the port before doing anything else:
  `ss -tlnp | grep 9222` and `curl -s http://127.0.0.1:9222/json/version`.

## CDP client dependency, isolated

Do not install into the system Python. Use a task-local venv:

```bash
uv venv cdp-venv --quiet
uv pip install --python cdp-venv/bin/python websocket-client --quiet
./cdp-venv/bin/python <script>.py
```

## Reading a page: wait, or you will misdiagnose CDP

`Target.createTarget` returns before the document loads. Evaluating
immediately yields an empty title or `chrome-error://chromewebdata/`, which
reads as "CDP is broken" when the port and protocol are both fine. Poll for
`document.readyState === 'complete'` before reading, and treat
`chrome-error://` as a load failure to report, not a protocol failure.

`scripts/cdp_probe.py` runs the whole cycle — version, target creation,
load-wait, text read, close — and is the fastest way to prove a fresh install
is usable by agents.

## Isolating network from browser

When a page fails to load, separate the layers before blaming CDP: dump the DOM
from inside the snap with `--dump-dom <url>` to prove the sandbox has working
DNS and TLS. A `data:` URL that renders confirms rendering without touching the
network at all.
