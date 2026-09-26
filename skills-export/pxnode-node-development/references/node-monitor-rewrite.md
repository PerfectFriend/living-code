# PXNode Node-Monitor Rewrite — session-validated notes (2026-08-24)

## Architecture of the monitor
- `~/bin/node-monitor.py` — GTK tray monitor, polls node REST API sequentially (one request at a time), ~60s cycle.
- Tabs: System / Services / Network / Chat / ParanoidX / Logs. **Economy tab was Isle legacy — removed** (user explicitly rejected Kingdom remnants).
- Repo copy exists at `~/ParanoidX/node-monitor.py`; live copy is `~/bin/node-monitor.py`. Edit bin, mirror to repo, commit both.

## Pitfalls found (real bugs fixed)
1. **Wrong port**: monitor defaulted to `http://127.0.0.1:8080`, node runs on `:8000`. All polls silently failed. Env override: `NODE_API`.
2. **JWT**: most `/api/*` endpoints return 401 without token. Loopback-exempt (no auth): `/api/health`, `/api/version`, `/api/system/status`, onion checks. Everything else needs `Authorization: Bearer <token>` from `POST /api/auth/login {"username":"admin","password":...}`.
3. **Credentials source for monitor**: read `~/.local/share/ParanoidX/.admin_password` (mode 0600, written by install.sh first-run). Fallback env `PXNODE_ADMIN_PW`. Cache token ~55 min.
4. **urllib + Tor proxy**: monitor must bypass global SOCKS proxy env (`build_opener(urllib.request.ProxyHandler({}))`) or every local poll dies.
5. **Dead legacy endpoints in poller** (economy/oracle, reserve/proof) returned 401 noise forever — audit what the poller calls against actual routes.

## Telegram alerts: transition-based, not per-poll
Build a flat state map each cycle (`proc:<name>`, `port:<num>`, `disk_high`, `temp_high`, `vpn_alive`, `failover_ok`), diff vs previous map, alert ONLY on transitions:
- down-transition → "⚠ процесс упал / порт не слушается"
- up-transition → "✅ восстановлен"
First run = silent baseline (`prev.get(k, v)`). Cooldown wrapper (`_send_tg_alert_cooldown`, 600s) still applies. This fixed "only disk-full alerts" complaint.

## Safe auto-restart (no infinite reboot loops)
- Restart trigger requires CONFIRMED death: health endpoint unreachable AND process absent from `/api/system/status` processes list (hung-but-alive ≠ restart), OR bridge lost while healthy. Plus 3 consecutive failed polls (~6 min).
- Loop guard: restart timestamps in sliding 1h window; >3 → pause auto-heal with **escalating backoff** (`pause_until = now + 1800 * 2^(n-4)`) stored as `_heal_paused_until` timestamp — NEVER `time.sleep(1800)` in the GTK/poller thread (freezes UI + poller).
- Maintenance touch-file `.maintenance` (<1h old in datadir) skips restarts.

## Chat tab data (SMP/XFTP/coturn/tor containers)
Real state comes from docker, not the node API:
- container status: `docker inspect <name> --format '{{.State.Status}} {{if .State.Health}}{{.State.Health.Status}}{{end}}'`
- SMP queues/messages: regex over `docker logs --tail 60` → `messages stored: (\d+), expired: (\d+), queues: (\d+)`
- XFTP files: `Expiration check: (\d+) files` and `Used (\d+)mb`
- cache size: `docker exec <name> sh -c 'du -sm .'`

## ParanoidX tab: bridge layers
Bridge chain state lives in `/api/system/status` → `bridge_chain` / `bridge` keys (`vpn1/vpn2/tor`: up/down/unknown). Render green/red/yellow per layer + protocol init state from `/api/paranoidx/status` → `protocols.<name>.active`.

## Services tab
App-level services = ports from `/api/system/status` (`ports[].port/listening/expected`) mapped to consumer lists (dashboard UI, VPN clients, XMPP clients...), plus serving processes (`processes[]`: name/pid/running/restarts) and docker infra.

## Deploy gotchas (monitor-specific)
- Swapping binary via `cat new > tmp && mv tmp target` **loses the exec bit** → systemd fails with 203/EXEC "Permission denied", unit flaps in `activating`. Always `chmod +x` after swap.
- `setsid nohup ... &` strips exported env vars from the child — don't rely on env-passing through nohup/setsid chains; prefer writing credentials to their canonical file (`.admin_password`).
- Monitor has PID-file single-instance lock; stale lock blocks even test imports of the module. Remove pid file when restarting manually.
- JWT debug lesson: when auth still 401s after adding token logic, add explicit `log()` lines to the login helper BEFORE deeper guessing — the running process may predate the edit (check `ps -o lstart=` vs file mtime) or the module-level PID-lock may abort test imports silently.
