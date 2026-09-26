# PXNode Node Monitor v2 — Reference

Verified live 2026-08-24 on torquemada (Linux, systemd user session).

## Architecture
- Monitor: `/home/thomas/bin/node-monitor.py` (canonical), copy committed to repo root `node-monitor.py`.
- Runs as systemd **user** unit: `ParanoidX-node-monitor.service` (`~/.config/systemd/user/`).
- Node API: Go binary `/home/thomas/bin/ParanoidX -listen :8000`, data dir `~/.local/share/ParanoidX/`.
- Poll cycle 120s (`POLL_INTERVAL` env). Sequential fetcher with Tor-proxy bypass (`ProxyHandler({})`).

## CRITICAL gotchas (all hit live)
1. **Stale unit path**: unit pointed at USB-backup copy `/run/media/.../Backup/PXNode/node-monitor.py`. All edits to ~/bin were ignored. Fix: `sed -i ExecStart` in unit + `systemctl --user daemon-reload`. ALWAYS check `pgrep -af` WHICH file actually runs before debugging behavior.
2. **psutil hang**: `psutil.cpu_percent(interval=0.5)` inside the poller thread blocked indefinitely on this kernel → whole monitor froze silently. Use `interval=None` (non-blocking) or move off the poll thread.
3. **Port drift**: monitor had hardcoded `:8080`, node listens on `:8000`. Read the port from one source.
4. **JWT**: all protected endpoints return 401 without a token. Login via `.admin_password` file (0600) in DATA_DIR; cache token ~55min.

## Health model
- Real state from single loopback-exempt endpoint `GET /api/system/status`: processes (PID/CPU/RAM/restarts), ports, resources (disk/temp/load), bridge chain vpn1/vpn2/tor, failover state, top servers.
- `GET /api/health` alone is insufficient ("healthy" while services are dead).
- Docker containers (smp/xftp/coturn/tor): health via `docker inspect --format '{{.State.Status}} {{.State.Health.Status}}'`; SMP queues/messages parsed from `docker logs ... | grep "messages stored"`; XFTP files/MB from "Expiration check"/"Used Nmb"; cache size via `docker exec <c> du -sm .`.
- Onion services: read `$DATA_DIR/tor/hidden_services/*/hostname`; QR via python `qrcode` pkg (installed with `pip install --user --break-system-packages qrcode`); show in GTK dialog + clipboard copy.

## Telegram alerting
- Token/chat-id files: `~/.config/opencode-tg-bot.token` / `.chat`. Direct connection (bypass Tor proxy env), timeout=10.
- Send alerts ONLY on state TRANSITIONS (prev vs cur map of booleans per process/port/threshold) — never per-poll spam. Cooldown 600s for degraded-level noise.

## Self-healing safety rules (user-mandated)
- Restart node ONLY when death is confirmed: API unreachable AND process absent (or bridge lost >5min), after 3 consecutive failed polls (~6 min).
- Loop-guard: >3 restarts/hour → pause auto-heal with exponential backoff (30m ×2^n) + urgent TG alert "нужен ручной разбор".
- Maintenance touch-file `.maintenance` (<1h old) suppresses restarts.
- Degraded (disk/temp) → alert only, NEVER restart.

## Stack dump technique
`faulthandler.enable(file)` at startup + SIGUSR1 handler calling `faulthandler.dump_traceback()` — NON-fatal, do NOT sys.exit in the handler (first attempt killed a healthy process). Stacks appear via `journalctl --user -u ParanoidX-node-monitor.service`.

## Debug checklist when "monitor sees nothing"
1. `pgrep -af node-monitor` — which script file actually runs?
2. `systemctl --user cat ParanoidX-node-monitor.service` — is ExecStart path correct?
3. Manual probe: login + time each endpoint (all should total <1s).
4. USR1 stack dump if poller stalls between cycles.
