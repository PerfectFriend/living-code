# PXNode session notes — 2026-08-24 evolution sprint

## What was built (context for future sessions)
- `GET /api/system/status` — aggregated health: processes (pgrep -f pattern,
  ps for CPU/RSS), expected-port checks, bridge chain, onion reachability,
  resources (load/mem/disk/temp from /proc + free + df), top-3 server ranking.
  Loopback-exempt route registered in cmd/ParanoidX/main.go BEFORE the /api/
  RequireAuth catch-all (order matters — catch-all would shadow it).
- Supervisor (`supervisor.go`): 30s tick, pgrep per supervised proc,
  restart via stored command, alerts ring buffer (200), auto-restart toggle
  API `/api/system/supervisor`.
- Dashboard pages added: «Монитор» (render_monitor), «Протоколы»
  (render_protocols), RC self-check panel in render_dashboard (9 live checks).
- Protocol registry `internal/protocols/`: interface Protocol
  {Name, Category, Binaries, InstallScript, Start, Stop(ctx,ref), Status, Test}.
  Note Stop takes ref (kill by config path). Drivers wrap existing binaries;
  install via sudo -n bash scripts/protocols/<name>.sh.
- Version: internal/common/version.go `BuildVersion = "1.0.0-rc1"`.

## Free VPN subscription sources (tested live 2026-08-24)
Working raw lists (plain URI-per-line or base64):
- mahdibland/V2RayAggregator master/sub/sub_merge.txt (~4k URIs)
- mahdibland/V2RayAggregator master/Eternity (b64)
- Epodonios/v2ray-configs main/All_Configs_Sub.txt (~7k)
- MatinGhanbari/v2ray-configs main/subscriptions/v2ray/all_sub.txt (~4k)
- mfuu/v2ray master/v2ray (b64)
- ermaozi/get_subscribe main/subscribe/v2ray.txt
barry-far Splitted-By-Protocol files also work but ~99% dead servers.
Reality check: out of ~15k fresh URIs only ONE new vless survived testing;
the old shadowsocks pool was best. Dead-server ratio is the norm.

## Config test pipeline (config_testing.go)
xray-family probe = temp xray with SOCKS inbound on free port + outbound built
from the share-URI (supports reality/tls/flow/fingerprint), then:
connect+ping via gstatic generate_204 through proxy; speed via cloudflare
__down?bytes=2000000 capped at 5s. OpenVPN = parse `remote host port`, TCP dial
+ read. WireGuard = UDP endpoint resolve. Test-all cycle: sequential probes,
delete dead sub-* files only (never user configs), save ranking.json scored as
10000 − latency_ms + speed_KBps.

## Gotchas
- `*_test.go` is excluded from normal Go builds → name helpers `*_testing.go`.
- systemd user unit had stale binary + wrong datadir (simplex-node) on :8000 —
  "invalid credentials" for a correct password means check which process owns
  the port (`ss -tlnp | grep :8000`) before touching auth.
- systemctl --user stop may hang on Restart=always units; kill PID instead and
  let Restart bring it back after daemon-reload of fixed unit file.
