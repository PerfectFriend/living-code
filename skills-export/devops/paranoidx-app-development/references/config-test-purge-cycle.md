# Config testing, purge cycle & ranking (commits 24561ab+, validated 2026-08-24)

Session-proven patterns for real VPN-config connection testing in the ParanoidX dashboard.
Complements `subscriptions-vpn-configs.md` (storage/API/pitfalls there remain valid).

## Endpoints

- `POST /api/config/test` `{path}` — single config test.
- `POST /api/config/test-all` `{refresh_subs?, delete_dead?}` — sequential test of every
  listed config → ranking saved → optional purge of dead ones.
- `GET /api/config/ranking` — live configs sorted best→worst from
  `client-bridge/ranking.json`.
- Route registration lives in `internal/api/api.go`; implementation in
  `internal/api/config_testing.go`.

## How a single test works (real connections only)

- **vless/vmess/trojan/ss URIs**: start temp xray (`~/bin/v2ray/xray run -c /tmp/pxtest-*.json`)
  with SOCKS inbound on a free port + outbound built from the URI
  (Reality/TLS/alpn/fingerprint/flow all parsed). Latency = time of
  `https://www.gstatic.com/generate_204` through the tunnel; speed = download of
  `speed.cloudflare.com/__down?bytes=2000000` capped at 5 s.
- **openvpn**: parse `remote host port`, TCP dial + read proof-of-life bytes.
- **wireguard**: UDP Endpoint resolve.
- Path allowlist: only `~/.local/share/ParanoidX/client-bridge/**` and `~/ParanoidX/configs/**`.

## Pitfalls learned

1. **Go `_test.go` naming trap:** a file named `config_test.go` in package `api` is treated as
   a test file and EXCLUDED from normal builds → `undefined: ConfigTestHandler`. Name it
   `config_testing.go`.
2. **Ranking score:** `10000 − latency_ms + speed_bps/1024` (higher = better). Unknown
   latency ranks low (−5000).
3. **Purge safety:** only delete dead files whose basename starts with `sub-` or `imported-`;
   user's own `.ovpn`/manual configs are protected.
4. **Stale server after kill:** after swapping binaries, verify no old process still holds
   port 8000 (`pgrep -f "ParanoidX -listen"` + curl health) before restarting — a lingering
   old binary answers with 404 on new endpoints.
5. **Sidebar role hardcode:** `<div id="user-role">Operator</div>` in dashboard.html was never
   updated by JS while API returned admin. Fix: `applyRole()` fills `#user-name/#user-role/
   #user-avatar` from `/api/user/profile`. Never hardcode profile data in HTML templates.

## Dashboard UI (main.js)

- Per-config «🧪 Тест» button; results table «🧪 Результаты тестирования» with progress div;
  «💀 Тест ВСЕХ + очистка мёртвых» runs server-side full cycle then reloads;
  «🏆 Рейтинг живых серверов» with 🥇🥈🥉 medals and score column.
- Results cached in `window._cfgTestResults` so page re-renders keep them.
- Sub-refresh button polls `/api/config/list` until file count changes (max ~36 s) before
  reloading the page.

## Verified result (2026-08-24)

222 configs tested sequentially (~7 min): 4 live (3 shadowsocks ~120 ms / 2.5–3 MB/s +
atlanta ovpn), 218 dead purged automatically. Free barry-far vless/vmess/trojan servers were
mostly dead (TCP open but tunnel EOF) — honest ❌ rows are correct behavior; never fake green
badges.
