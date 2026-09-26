# Network Access — Polymarket via ParanoidX-style VPN Chain

## Interceptor fingerprint (how to detect a blocked/fake connection)
- Direct / Tor / system-Tor often hit a provider cert-interception.
- `curl` to gamma-api.polymarket.com returns `*juegoilegal.es` (Spanish
  regulator `*.juegoilegal.es`, CN `DIRECCION GENERAL DE ORDENACION DEL JUEGO`).
- A `HTTP 200` from curl/requests is NOT proof — it may be the interceptor.
- WebSocket attempt reveals truth: `CERTIFICATE_VERIFY_FAILED` / `Hostname
  mismatch` / `BIGipServer...juegoilegal.es` in handshake = intercepted.

## Working chain (verified 2026-08-24)
- Multi-hop: VPN1 -> VPN2 -> Tor, NL exit. Encrypts end-to-end; interceptor
  cannot see destination.
- ParanoidX example: SOCKS5 `127.0.0.1:10815`, external IP `144.31.237.76`
  (Eygelshoven, Netherlands).
- Verify: `curl -x socks5h://127.0.0.1:10815 https://api.ipify.org` ->
  NL IP (NOT your ISP IP, NOT 79.116.x).
- Through chain: Gamma REST `HTTP 200` with REAL data; CLOB `book` works.

## Proxy wiring for the backtest client
- `src/backtest/client.py`: `DEFAULT_PROXY = os.environ.get("POLYMARKET_PROXY",
  "socks5h://127.0.0.1:10815")`.
- `requests` session: `s.proxies = {"http": proxy, "https": proxy}`.
- `websocket-client` for WS: `ws.connect(url, sslopt={'cert_reqs':0},
  http_proxy=proxy.replace('socks5h','socks5'), proxy_type='SOCKS5')` —
  but WS is DPI-blocked even via chain, so use polling instead.

## Notes
- Tor (9050/9150) on the host is itself intercepted here. Do not trust it.
- Do NOT modify the live ParanoidX node (`/home/thomas/ParanoidX`,
  `/home/thomas/.local/share/ParanoidX`) — it serves real clients.
- When adding your own subscription, prefer an isolated xray instance on a
  separate port (e.g. 10816) rather than editing the node's config.
