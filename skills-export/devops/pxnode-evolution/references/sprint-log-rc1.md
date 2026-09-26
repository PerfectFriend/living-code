# Sprint log RC1 — patterns validated 2026-08-24

## Background loops wired in cmd/ParanoidX/main.go
- Supervisor: `api.GetSupervisor().Start()` — 30s watchdog, per-process auto-restart toggle.
- `api.StartSubAutoRefresh()` — re-fetches VPN subscriptions every N minutes from
  auto-config field `interval`; 0 → polls config every 5m for a change.
- `api.StartFailover()` — probes active vpn2 config every 2m with a real tunnel
  request; on failure switches to best live server from ranking.json + alert.
- Pattern for new loops: idempotent Start(), mutex-guarded state struct,
  status exposed through `/api/system/status` (failover key), toggle through
  supervisor POST endpoint (`{"name":"failover","auto_restart":bool}`).

## First-run wizard
- `internal/api/wizard.go`: 4 steps (password/subs/servers/tested) detected
  from filesystem state (.admin_password presence, auto-config subscriptions
  count, ranking.json live_count/mtime). Dashboard banner until all_done.

## Protocol drivers outside xray family
- hysteria2: `hysteria2_testing.go` (NOTE: `_testing` suffix, not `_test.go`,
  else Go excludes from build). URI→client JSON + real test via temp hysteria2
  binary with local SOCKS5 inbound.
- XMPP: `scripts/protocols/xmpp.sh` installs prosody (loopback-only), appends
  HiddenServiceDir/Port for port 5222 to torrc-server if missing, SIGHUPs tor,
  waits for hostname file. Registry driver Status = `systemctl is-active prosody`.
  OMEMO client adapter still TODO.
- Install scripts are sudo-gated; NOPASSWD whitelist documented in
  docs/SUDO-WHITELIST.md — without it the dashboard install button errors.

## Docs deliverable workflow
- Russian user guide at docs/USER-GUIDE-RU.md, regenerated after major sprints,
  delivered as Telegram document:
  `hermes send --to telegram:-1004431090317:252 "MEDIA:/abs/path.md"`
- Full-revision facts before writing docs: `go list ./... | wc -l`, route count
  via grep of mux.Handle across internal/api, dashboard page list via grep
  load('...') in main.js, LOC via find+wc.

## Pitfalls hit this cycle
- Duplicate method declarations appear when two agents add the same helper
  (SetTester added twice in proxy/manager.go) — grep before adding.
- Failover initially read vpn2_config as if it contained the URI; it stores the
  PATH of the active config file — resolve then read.
- execute_code python heredocs with nested quotes break; prefer writing patch
  scripts to /tmp files or use patch tool.
