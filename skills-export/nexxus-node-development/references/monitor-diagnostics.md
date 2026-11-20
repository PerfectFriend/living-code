# Monitor diagnostics: proving what the monitor actually sees

Use when the owner says the monitor «не видит ноду», «кнопки ничего не делают» or «оповещения сыпятся» — before changing code, produce the evidence artifact, then fix.

## 1. Frontend telemetry (proves what the webview received)

- Command `ui_log_cmd(line: String)` appends one line to `~/.nexxus/monitor-ui.log` (mode 0600 dir, capped at 1 MiB — the file is truncated on write past the cap).
- JS calls it: at `init()` (once), after every `guardian_status_cmd` payload, and in the catch of the status fetch.
- Rust calls it: `health_loop` start, every health tick, and inside `guardian_status` (live ok / error / timeout).
- Read it: `tail -f ~/.nexxus/monitor-ui.log`. Healthy shape:
  - `init: JS старт, title=…`
  - `[rust] health_loop: старт` → `[rust] health_loop: Telegram-старт отправлен` → `[rust] health_loop: тик ок, node_id=… uptime_ms=…` every 10 s
  - `status: {"state":"Running","node_status":{"node_id":"…","version":"…","uptime_ms":…}}` every 5 s
- Interpretation:
  | Symptom in the log | Meaning |
  |---|---|
  | only `init:` line, no `status:` | `fetchStatus` never completed → the invoke hangs or JS died before it |
  | `[rust] guardian_status: live ok` present, no JS `status:` line | the command hangs AFTER the live query (look for a mutex deadlock or a lock held across an await) |
  | `status:` present but `node_status: null` / `state: Stopped` | the node is unreachable from the monitor → check ports/config |
  | `status ERROR: …` | the invoke rejected — the error text names the failing command |
- Start a fresh investigation by removing the file (`rm ~/.nexxus/monitor-ui.log`) and restarting the monitor.

## 2. Headless self-test (proves the backend path without a display)

`~/.local/bin/nexxus-desktop --selftest-guardian` prints one JSON line:
`{"get_node_status_ms":…,"get_node_status":…,"guardian_status_ms":…,"guardian_status":…}` and exits.
It exercises the real `get_node_status()` (WS auth + `node_status` on the live node) and the real `guardian_status()` assembly. Use it to separate «backend broken» from «frontend broken» in one command — no DISPLAY, no Xvfb, no screenshot.

## 3. Independent node liveness (do not rely on the monitor)

- `systemctl --user is-active nexxus-node.service` + `systemctl --user show nexxus-node.service -p ExecMainPID` — the node must be owned by systemd, not by the monitor (`ps -o pid,ppid,cmd -p $(pgrep -x nexxusd)`; PPID = the monitor ⇒ unsupervised copy).
- `ss -ltnp | grep -E ':4001|:4010'` — the port owner must be nexxusd.
- WS roundtrip: `api_probe` / `scripts/ws_auth_smoke.py` (auth id=0 → method id=1, fresh connection per method).

## 4. Install/restart order (avoids `Text file busy` and stale binaries)

1. `systemctl --user stop nexxus-monitor.service`
2. `pkill -x nexxus-desktop`; `rm -f ~/.nexxus/monitor.lock`
3. copy the fresh build → `~/.local/bin/nexxus-desktop` (and `nexxusd`)
4. `systemctl --user start nexxus-monitor.service`
5. verify: `readlink /proc/$(pgrep -x nexxus-desktop)/exe` → `~/.local/bin/nexxus-desktop`

## 5. Screenshots

An X11 root grab shows nothing for native Wayland apps — that is not a broken UI. Whole-screen evidence on this KDE session: `WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=/run/user/1000 spectacle -b -n -o screen.png`, then read the PNG. For the monitor's own window, the tray-only app hides the window at startup: open it from the tray (user action) or use the telemetry file instead of pixels.

## 6. Telegram noise

Notifications are sent only by the monitor (`notify_*` in `telegram.rs`); the daemon never sends PoR reports. «Безостановочные» PoR reports came from the health-loop task repeating every tick — check the due-timestamp rule and the `por_enabled` flag before touching Telegram itself.
