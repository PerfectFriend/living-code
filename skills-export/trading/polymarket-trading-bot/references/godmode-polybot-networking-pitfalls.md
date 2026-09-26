# GodModePolyBot networking & client pitfalls (validated 2026-08-25)

Hard-won fixes from building live cross-platform arb (Polymarket↔Kalshi)
and the Telegram bot on the ParanoidX SOCKS chain. All verified working.

## Proxy chain facts
- Chain endpoint: `socks5h://127.0.0.1:10815` (VPN1→VPN2→Tor). Provider
  intercepts direct Polymarket/Kalshi TLS (juegoilegal.es cert) — always
  go through the chain.
- **aiohttp does NOT read HTTP_PROXY env.** Plain `ClientSession()` resolves
  DNS locally → SSL hostname-mismatch through the interception. Fix:
  `aiohttp_socks.ProxyConnector.from_url("socks5://...", rdns=True)`.
  - aiohttp_socks rejects `socks5h://` scheme — normalise to `socks5://`
    and set `rdns=True` (that IS remote DNS).
- **httpx DOES read env proxies** — this bites in reverse: modules that
  export HTTP_PROXY globally (e.g. clob.py does `os.environ.setdefault`)
  make *other* clients in-process route LOCALHOST calls through Tor chain
  → "Server disconnected without sending a response". Fix for any local
  API client: `httpx.AsyncClient(trust_env=False)`.

## Bot ↔ local API
- Uvicorn closes idle keep-alive connections (~5s); reused httpx conns get
  RemoteProtocolError. One retry on RemoteProtocolError fixes the symptom —
  BUT if HTTP_PROXY leaked into the process (see above), retrying hits the
  same wall: fix the ROUTE (`trust_env=False` / NO_PROXY), not the retry.
- **python-telegram-bot inherits the leaked HTTP_PROXY too**: api.telegram.org
  through the chain → one network hiccup kills polling with an unhandled
  `TimedOut` and the bot silently dies. Fix: set
  `NO_PROXY=api.telegram.org,127.0.0.1,localhost` in run_bot() BEFORE building
  the app, and wrap `run_polling()` in a restart-on-crash loop (10s backoff).
  Verified 2026-08-25 evening.
- Telegram handlers must NOT mix MarkdownV2 with unescaped `-`.
  Use plain `parse_mode="Markdown"` for free-form Russian text.
- Port 6666 is browser-blocked (unsafe-port list). Project canonical API
  port is now **3888** (migrated everywhere: .env, cli defaults, server.py,
  web/src/config.ts AND the built web/dist bundle — patch the bundle too or
  the dashboard keeps calling the old port).
- Full-screen SPA auth gates: mount static dashboard at BOTH `/` and `/app`;
  built index.html references assets with absolute `/assets/...` paths, so a
  single `/app` mount breaks asset loading ("Not Found" JSON in browser).
- `uv run` does NOT load `.env` automatically and background spawns don't
  inherit inline `VAR=val` prefixes reliably. For services: load dotenv in
  code (`load_dotenv()`) BEFORE importing clients, or start via
  `.venv/bin/python` with `set -a; source .env; set +a`.

## Kalshi (read-only public data, no account needed)
- Host: `https://api.elections.kalshi.com/v1`. Prices are integer CENTS
  (yes_bid=9 → $0.09). `/markets` requires `tickers=` param (comma list,
  batch ~20); discover tickers via `/events?status=open`.
- Cross-matching PM↔Kalshi by question text: naive SequenceMatcher at 0.6
  threshold produces FALSE matches ("Musk visit Mars" ↔ "Trump South Korea"
  at 0.60, fake 9000bps edge). Require similarity ≥0.85 AND shared subject
  keywords after stopword removal.
- Gamma `outcome_prices` is often None/empty — take PM prices from live
  orderbooks (best ask), fetch books only for matched pairs.
- Live-data reality check: open Kalshi events rarely overlap PM top markets;
  zero matches can be the CORRECT result, not a bug.
