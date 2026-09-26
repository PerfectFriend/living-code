# godmode-polybot: WebSocket through the ParanoidX chain

Context: godmode-polybot (Polymarket trading bot, Go + Python). On this host
`clob.polymarket.com` is intercepted directly AND via Tor (provider/geo block
serving `*.juegoilegal.es` certs), so a plain `websockets.connect()` leaks to the
interceptor and a Tor path is also captured. The only clean egress is the
ParanoidX SOCKS5 chain at `socks5h://127.0.0.1:10815` (VPN1→VPN2→Tor, fail-closed).

## Fix applied (commit `2effb7a`)
- `src/clients/websocket.py`: `websockets.connect()` now passes
  `proxy=os.environ["POLYMARKET_PROXY"]` (websockets >= 14 supports native
  SOCKS via the `proxy=` kwarg; the `socks5h` scheme tells it to resolve DNS
  remotely through the proxy — critical, local DNS resolution hits the
  interceptor's cert). 60s `close_timeout` + `ping_interval`/`ping_timeout`.
- **Fail-closed**: if `POLYMARKET_PROXY` is unset, raise at connect time — never
  fall back to a direct socket. Aborted-without-chain data is worse than no data.
- `config.yaml` + `src/config.py`: ws_host corrected from the dead
  `wss://clob.polymarket.com/ws` (404 on handshake) to
  `wss://ws-subscriptions-clob.polymarket.com/ws/market`. The old URL 404'd on
  every handshake — a silent dead feed.
- Live smoke: `connect(): True state: WSConnectionState.CONNECTED` through the chain.

## Reusable gotchas for ANY future Polymarket/Kalshi work from this host
- aiohttp client: `ProxyConnector.from_url("socks5://127.0.0.1:10815", rdns=True)`
  — aiohttp does NOT parse `socks5h`, normalize to `socks5` + `rdns=True` or you
  get an SSL hostname mismatch from the interceptor.
- `ClobClient` reads proxy from `POLYMARKET_PROXY` (.env), NOT `HTTP_PROXY`.
  Tests without `load_dotenv()` silently return 0 markets.
- `uv run` does NOT load .env and isolates env; background Hermes processes don't
  inherit inline `VAR=val` — `set -a && source .env && set +a` before `uv run`.
- Always verify with a real connect, not just a green import/build.

## Verification
`uv run pytest tests/ -q` → 60 passed (11 warnings). Then manual
`connect() through chain == CONNECTED`.
