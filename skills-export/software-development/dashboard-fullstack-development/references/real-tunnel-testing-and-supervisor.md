# Real-Tunnel Testing + Self-Healing Supervisor (PXNode patterns)

Session-proven patterns from the PXNode dashboard evolution (Aug 2026). All code
lives in PXNode repo: `internal/api/config_testing.go`, `internal/api/supervisor.go`,
`internal/api/system_status.go`, `internal/protocols/`, `scripts/install.sh`.

## 1. Real-Tunnel Config Testing (xray/hysteria2 family)

Goal: config "Test" button proves a tunnel actually works. NO simulation.

Steps:
1. Free local port: `net.Listen("tcp","127.0.0.1:0")`.
2. Convert share-URI → runtime client JSON with local SOCKS5 inbound:
   - vless/trojan: regex `^(\w+)://([^@]+)@([^:]+):(\d+)(\?[^#]*)?`; params map from query;
     streamSettings per security=tls/reality (sni, pbk, sid, fp default "chrome"), flow passthrough.
   - hysteria2 (`hy2://` too): auth@host:port?sni&insecure → JSON {server, auth, tls{sni,insecure}, socks5{listen}}.
   - vmess new-style (`vmess://uuid@host:port?…`) reuses vless builder.
3. Write temp config, spawn runtime binary with context timeout (~25s):
   - xray: `xray run -c tmp.json -format json`
   - hysteria2: `hysteria2 client -c tmp.json --disable-update-check`
4. Wait ready: TCP-dial socks port, 30×100ms.
5. Latency: GET https://www.gstatic.com/generate_204 via SOCKS5 dialer
   (`golang.org/x/net/proxy.SOCKS5` then assert DialContext interface).
6. Speed: GET https://speed.cloudflare.com/__down?bytes=2000000, read ≤5s → bytes/sec.
7. `defer cmd.Process.Kill()`.

OpenVPN fallback (no root tunnel): parse `^\s*remote\s+(\S+)\s+(\d+)`, TCP-dial + read a few bytes as liveness proof.
WireGuard: parse `Endpoint = host:port`, UDP dial best-effort.

Reality check: free public subscription servers are mostly DEAD (TCP open but tunnel EOF).
Honest FAIL results ARE the feature — never fake success.

Pitfalls:
- Go file with these handlers must NOT end in `_test.go` (build-excluded) → use `_testing.go`.
- Reality outbound needs fingerprint (e.g. "chrome") or handshakes fail.
- Dedupe subscription URIs by host:port across all sources before saving.

## 2. Self-Healing Supervisor

`Supervisor` struct: restart counters, alert ring buffer (~200), autoRestart map (default ON),
goroutine tick 30s. Each tick: for each supervised proc (pgrep -f cmd-pattern) dead → run
restart command → counter++ → alert. Expose:
- GET `/api/system/supervisor` — per-service auto_restart + restart count
- POST same `{name, auto_restart?|force_restart?}` — toggle or manual restart (pkill + delayed restart)

Start supervisor once from main after auth init; guard double-start.

## 3. Aggregate Status Endpoint (for tray monitor)

GET `/api/system/status` — loopback-exempt (no JWT; check RemoteAddr IsLoopback in a route
registered BEFORE the /api/ RequireAuth catch-all):
- processes: pgrep -f pattern → pid → ps %cpu,rss
- ports: expected list TCP-dial 700ms
- bridge_chain: try status script else tor port probe
- resources: /proc/loadavg, free -m, df -P datadir, thermal_zone0/temp
- servers: top-3 of ranking.json
- alerts: supervisor ring buffer
Python tray monitor polls ONLY this endpoint and raises desktop notifications on:
dead procs, down ports (except known-optional), disk>85%, temp>85°C, live_count==0.

## 4. First-Run Wizard

GET `/api/wizard/status`: steps computed from live state —
password changed (.admin_password file absent), subscriptions added (auto-config.json),
ranking has live_count>0, ranking.json exists (test ran). Dashboard banner until all_done.

Installer (`scripts/install.sh`) generates random admin password on first run — NEVER hardcode
(the old hardcoded password was an audit HIGH finding). Save 0600 to `.admin_password`,
print to stdout so install.sh can capture from journal.

## 5. Deploy on the host (systemd user unit)

Production runs via `~/.config/systemd/user/ParanoidX.service` → `~/.bin/ParanoidX`
(datadir ~/.local/share/ParanoidX). Deploy sequence:
1. Build in repo; atomic mv swap BOTH repo binary AND ~/bin binary (`cp` fails "Text file busy").
2. Kill running PID — systemd Restart=always brings up the new one.
NEVER run a manual ./ParanoidX beside the unit (port conflict). Beware stale ~/bin binaries
with wrong datadir silently answering on :8000 (symptom: login 401 "invalid credentials").

## 6. Node test-harness gotchas (eval-based JS testing)

When load-testing dashboard main.js under node eval:
- Mock elements need: textContent setter that escapes into innerHTML (defineProperty),
  insertAdjacentHTML shim, classList/setAttribute/focus no-ops.
- Cache mock elements by selector key — fresh mkEl per call makes renders "vanish".
- Strip trailing `if(document.readyState==='loading')…` block before eval; expose D via global.
- Race each page render against a 15s timeout; count chars; flag `<div class="loading">` prefix as stuck.
