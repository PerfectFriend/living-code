name: node-monitor
description: Class-level skill for ParanoidX node health monitoring, auto-healing, and QR-based onion-service dashboard.
version: 1.0.0
author: Hermes Agent + Thomas
license: MIT
platforms: [linux]

# Scope
This skill governs the `node-monitor.py` system tray monitor for the Royal ParanoidX Transport Node (PXNode). It covers:
  - Health polling via `/api/health` + `/api/system/status` with JWT-authenticated API calls
  - Supervisor state tracking: processes, ports, resources, failover status
  - Auto-heal policy: restart only on confirmed node death (API unreachable + no processes), degraded ≠ restart
  - Loop-guard backoff: exponential pause after 3+ consecutive failed restarts
  - Onion hidden-service discovery + QR-code generation for each HS
  - Dashboard tab rendering: System, Network (with QR), ParanoidX (bridge + protocol layers), Chat (SMP/XFTP stats), Services
  - Telegram alert routing: state-transition-only alerts, cooldown, consecutive-failure tracking
  - Cleanup of Kingdom/royal/Iste legacy code (royal-bot, liberty-voice, royal.enabled, etc.)

# Dependencies
  - Python 3.9+ with `qrcode` package
  - `gi.repository` (PyGObject) for GTK tray
  - `polars` / `psutil` for system info
  - Node binary at `~/.local/bin/ParanoidX` (or configurable via `NODE_BIN` env)
  - API at `http://127.0.0.1:8000` with JWT token at `~/.local/share/ParanoidX/.admin_password`

# Key Classes / Structure
  - `Monitor` — GTK-based system tray monitor (window + dock icon)
  - `Poller` — sequential HTTP poller (`fetch_json`, `_poll`, `_poller_loop`)
  - `HealthState` — enum: `healthy`, `degraded`, `down`, `syncing`, `unknown`
  - `BridgeState` — VPN1/VPN2/Tor status + bridge connection
  - `Failover` — auto-heal policy, 3-consecutive-down guard, backoff

# Trigger
Run the monitor via `hermes chat -q "Start node monitor"` or `python3 /home/thomas/bin/node-monitor.py`.
On fresh install, also run `bash /home/thomas/ParanoidX/scripts/install.sh` to set up binary, systemd unit, and `.admin_password`.

# Pitfalls / Known Issues
  - **Stale backup monitor**: The USB-bakup copy at `/run/media/*/Backup/Projects/PXNode/node-monitor.py` auto-respawns via systemd and overwrites changes in `~/bin/`. Fix: run `install.sh` or kill the backup process before editing.
  - **JWT timeout**: Token is cached for 55min; after expiry `_get_jwt()` re-logins. If `.admin_password` is missing, env `PXNODE_ADMIN_PW` is the fallback.
  - **401 on /api/chat/status**: Normal when no credentials configured — the monitor silently treats it as "no data" but still shows health from `/api/system/status`.
  - **QR-generation lag**: `qrcode` render + dialog creation may block the GTK main loop briefly; the dialog is modal and non-blocking in practice.
  - **Loop-guard backoff**: After 3 consecutive restarts the auto-heal pauses for `1800 * 2^(n-4)` seconds. Manual intervention required.

# Files
  - `~/.hermes/skills/node-monitor/SKILL.md` — this file
  - `~/.hermes/skills/node-monitor/references/` — session-specific detail, error transcripts, API doc excerpts, onion-hostname -> QR map
  - `~/.hermes/skills/node-monitor/templates/` — starter configs, example `admin_password` layout, QR dialog script scaffolding
  - `~/.hermes/skills/node-monitor/scripts/` — verification scripts (`check_health.sh`, `qr_test.py`, `cleanup_royal_legacy.py`)
  - `~/.local/bin/ParanoidX` — built binary
  - `~/.local/share/ParanoidX/.admin_password` — random password generated on first install
  - `/home/thomas/bin/node-monitor.py` — the runtime monitor script

# Verification
  - `python3 -m py_compile /home/thomas/bin/node-monitor.py` → COMPILE-OK
  - `go build ./... && go test ./internal/radio/ ./internal/apps/px-radio/` → all ok
  - Health: `healthy: True` on `/api/health`
  - `journalctl --user -u ParanoidX.service` shows no restart-loop errors after first 3-try guard
  - QR dialog: clicking an onion service produces a savable PNG + copied URL to clipboard

# Related Skills
  - `hermes-agent` — for spawning / orchestrating the monitor as a sub-process
  - `send-report-to-bot` — for Telegram alert delivery (already exists in library)
  - `skill-creator` — for future subclasses of this monitor for other deployments