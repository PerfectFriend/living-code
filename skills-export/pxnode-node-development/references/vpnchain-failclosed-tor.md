# PXNode VPN-chain (fail-closed Tor egress) — 2026-08-24

## Problem solved
Tor hidden-service process on the node made outbound guard connections DIRECTLY —
provider saw Tor traffic + node real IP was exposed as guard contact point. User
explicitly: «не позволяй тору лезть напрямую».

## Architecture: internal/vpnchain (new package)
- `chain.go` — parses share-URIs (vless REALITY/tls/ws/grpc, vmess b64-json,
  trojan, ss plain + ss-b64 incl. ss2022 keys containing `/`) into xray outbound
  maps; `BuildConfig(raw1, raw2)` assembles chained xray config: inbound
  SOCKS 127.0.0.1:**10815** → outbound `hop1` → outbound `proxy` with
  `streamSettings.sockopt.dialerProxy = "hop1"` (xray-native chained dialing).
- `supervisor.go` — 30s tick. If process+SOCKS alive → exit. Else: regenerate
  from pointer files (`vpnchain/active_vpn1|2`, contain PATHS to config files),
  fallback `rebuildFromRanking()` (client-bridge/ranking.json reachable + TCP
  `tcpAlive()` 3s check — stale ranking entries are skipped), restarts chain.
- `EnsureTorrcChained(dataDir)` — idempotently rewrites
  `tor/torrc-server` adding `Socks5Proxy 127.0.0.1:10815` (removes old lines).
- Status exported to `/api/system/status` as `vpnchain{enabled,socks_ok,
  restarts,last_error,exit_ip}`.
- `ProbeExitIP()` — hand-rolled SOCKS5 client (greeting→CONNECT api.ipify.org:80
  →parse HTTP body). Used because: node routes through Tor env vars; do NOT use
  plain http.Get — it would leak or fail. Cached 60s.

## CRITICAL pitfalls (all hit live)
1. **Xray 26.x removed `allowInsecure`** — any outbound TLS settings containing
   it → whole config fails to load: "allowInsecure has been removed and migrated
   to pinnedPeerCertSha256/verifyPeerCertByName". Just omit it.
2. **`exec.CommandContext` with timeout kills the child at timeout** — used for
   a long-lived proxy process → died after 5s every supervisor tick. For
   daemons: `exec.Command` (no ctx), `cmd.Start()`, then `go cmd.Wait()` to reap.
3. **cmd.Process.Kill() without Wait() = zombie pileup.** Same bug was in
   `config_testing.go` / `hysteria2_testing.go` probes (75 zombies/hour from the
   failover loop probing every 2 min). Fix pattern: `defer func(){ _ = cmd.Process.Kill(); _ = cmd.Wait() }()`.
4. **Failover spam "активный сервер умер → переключено на X" every 2 min**
   was REAL: the ranked champion shadowsocks endpoint was TCP-dead; ranking.json
   was stale. Symptom-to-cause path: check the endpoint's TCP before blaming
   probe logic.
5. **`pgrep -f` check passes but SOCKS dead** — supervisor must verify the SOCKS
   port answers, not just process existence.
6. Xray chain with BOTH hops = same endpoint silently yields working SOCKS port
   but no throughput. Ensure hop1 ≠ hop2 (dedup by endpoint in rebuild).
7. Bash `</dev/tcp/host/port` inside ThreadPoolExecutor subprocess was broken
   (0/340 "alive" while manual check OK). Use python `socket.create_connection`
   for parallel scans.
8. vless URI parse: `streamFromQuery` must always produce a `streamSettings`
   map on the outbound — BuildConfig type-asserts it; nil map = panic
   (`interface conversion: interface {} is nil`). `ensureStream()` helper added.

## goida-vpn-configs subscription (AvenCores, githubmirror/1.txt)
- 12.6k URIs; 83.7% carry flag emoji → extractCountryCode() (flag regex over
  U+1F1E6 block, or 2-letter ISO in URL fragment) — NO GeoIP API needed.
- Country histogram 2026-08-24: CA 1400, US 689, SE 593, CH 575, NL 572,
  DE 484, LT 416, RU 399, JP 388, HK 387. NL unique endpoints: 340; TCP-alive: 277.
- Live exit example: vs-nl8.vibesignal.space:443 → real exit NL 144.31.237.76.

## Policy decisions (user-stated)
- Node is CLIENT-only: vless-server.service / vmess-server.service systemctl
  --user disable'd (they double-bound ports with chain probes → "address already
  in use"). Servers live on other nodes.
- Subscriptions: node fetches itself (fetchSubscriptions + maxPerSub lifted
  50→100000), nightly refresh+retest at 04:20 via `internal/api/nightly_retest.go`
  (in-node scheduler — user rejected external cron: «ни зависеть от внешних
  факторов»).
- Monitor (node-monitor.py) now caches `vpnchain.exit_ip` from system/status and
  renders chain state + restarts in ParanoidX tab.
