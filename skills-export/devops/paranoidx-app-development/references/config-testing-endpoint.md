# PXNode Dashboard — real config connection testing (validated 2026-08-24)

Session-proven patterns for `POST /api/config/test` (connect / ping / speed) added after
commit `ac2ab08`. Handler: `/home/thomas/ParanoidX/internal/api/config_testing.go`,
route registered in `internal/api/api.go`.

## Go pitfall: `*_test.go` filename

Naming the handler file `config_test.go` makes Go treat it as test-only — excluded from
normal builds, giving `undefined: ConfigTestHandler` even though the file exists.
Use `config_testing.go` for non-test source.

## Endpoint contract

- Request: `{ "path": "<abs path>" }`
- Path allowlist: `~/.local/share/ParanoidX/client-bridge/**` or `~/ParanoidX/configs/**`
- Response:
```json
{"path":"…","name":"…","proto":"vless","reachable":true,"latency_ms":812,
 "speed_bps":245123.4,"error":"","duration_ms":5300}
```

## Test method per protocol (REAL tests, no simulation)

### xray-family (vless / vmess / trojan / ss)
1. Parse share-URI → build xray outbound JSON. Support `security=tls|reality|none`,
   `sni`, `pbk`, `sid`, `fp` (default `chrome`), `alpn`, `flow`, `type` (network).
   New-style `vmess://uuid@host:port?…` (barry-far format) parses like vless;
   classic base64-JSON vmess is rejected with a clear error.
2. Start temp Xray (`/home/thomas/bin/v2ray/xray run -c tmp.json`) with SOCKS inbound
   on a kernel-assigned free port; poll-connect until SOCKS accepts TCP (~3 s timeout).
3. Latency = GET `https://www.gstatic.com/generate_204` through SOCKS5 dialer
   (`golang.org/x/net/proxy.SOCKS5`; assert the DialContext interface).
4. Speed = download `https://speed.cloudflare.com/__down?bytes=2000000` via same proxy,
   read-loop capped at 5 s → bytes/second.
5. Always kill the xray process (defer + context timeout 25 s).

### openvpn (.ovpn)
Regex `(?m)^\s*remote\s+(\S+)\s+(\d+)` → TCP dial (6 s timeout) + one read as proof of
life. Verified live: us-atlanta ovpn reachable, ~3.2 s.

### wireguard
Regex `Endpoint\s*=\s*(\S+):(\d+)` → resolve UDP addr (connectionless, best-effort).

## Honest-results principle

Most free barry-far servers are dead: TCP connects but the tunnel immediately EOFs.
The tool must report ❌ with the error string — do NOT soften into fake success.
Verified live: ovpn ✅ reachable; first 6 vless + 4 trojan configs all ❌ (dead servers),
which is the true state of the free-subscription pool.

## Frontend wiring (dashboard/assets/js/main.js)

- Per-row button: `<button onclick="D.cfgTest('<path>', this)">🧪 Тест</button>`
  (btn disabled + ⏳ label during test).
- Results card `#test-results-card` hidden until first result; rows rendered by
  `_testResultRow(r)` (badge ✓ OK / ✕ error-truncated-to-60-chars, ping мс,
  speed via `_fmtSpeed` — КБ/с or МБ/с).
- Batch: `cfgTestAll(btn)` runs first 10 files sequentially, toast summary ✅N ❌M.
- Cache results in `window._cfgTestResults` (dedupe by path, cap 50) so page re-renders
  repopulate the table.

## Harness note (Node runtime verification)

If esc()-rendered values come back empty in the harness: the mock createElement('div')
doesn't simulate textContent→innerHTML. Fix the MOCK (defineProperty that HTML-escapes
on textContent set), never the app code — real DOM does this natively.
