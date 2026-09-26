# Polymarket Network Access — verified findings (2026-08-25)

Environment: user's home Linux host (Ubuntu 26.04), network with MITM/geoblock on Polymarket.

## The blocker
- Direct `gamma-api.polymarket.com` / `clob.polymarket.com` → TLS cert
  `*.juegoilegal.es` (Spanish DIRECCION GENERAL DE ORDENACION DEL JUEGO, Madrid).
  The network intercepts/replaces the cert — direct access is dead.
- **Tor (127.0.0.1:9050) is ALSO intercepted.** A WebSocket handshake to
  `wss://gamma-api.polymarket.com/markets` returns
  `BIGipServer...` (F5) HTML from `juegoilegal.es`. The Tor exit is MITM'd.
- Plain `curl`/requests (verify on) to Gamma returns HTTP 200 but the body is
  the regulator's HTML page, NOT real Polymarket data — do NOT trust a 200 as
  success. Always assert the response is real JSON/market data.

## What WORKS
- A PRIVATE v2ray/vless tunnel with outbound in an allowed country
  (e.g. Netherlands) — encrypts end-to-end past the MITM. This is the
  user's ParanoidX client's job (it already runs xray; the live SOCKS5 exit is
  configured in that separate session). Use the SOCKS5 port it publishes.
- Reading the ParanoidX docs under `/home/thomas/ParanoidX/` (repo, not the
  runtime dir) confirms `9050` = Tor SOCKS and `10812/10813` = vless inbounds
  (incoming), NOT internet exits. Don't confuse them.

## What does NOT work (don't retry)
- Direct REST/WS to gamma/clob (cert MITM).
- Tor SOCKS 9050/9150 for Polymarket (exit MITM).
- Public `prices-history` for backtests: even with correct `market=<conditionId>`
  it returns `history:[]` for active and closed markets alike. Deep history is
  paywalled (Dune/atlas). Build a LIVE-signal watcher (WebSocket + current
  prices) for dry-run signal testing instead of historical backtest.

## Verification recipe (run before assuming connectivity)
```bash
# 1. TLS cert subject — if it's NOT *.polymarket.com, you're MITM'd
openssl s_client -connect gamma-api.polymarket.com:443 2>/dev/null \
  | openssl x509 -noout -subject
# 2. Real-data assertion (must be JSON array of markets, not regulator HTML)
curl -sS --max-time 15 "https://gamma-api.polymarket.com/markets?limit=1" \
  | head -c 200   # expect [{"id":..., not <html> regulator page
# 3. Through a SOCKS5 proxy:
curl -sS --max-time 25 -x socks5h://127.0.0.1:<PORT> \
  "https://gamma-api.polymarket.com/markets?limit=1"
```
