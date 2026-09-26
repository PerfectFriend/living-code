# Cross-platform arbitrage: Polymarket ↔ Kalshi via SOCKS chain

Verified 2026-08-25 in godmode-polybot (commits a635dcc, e63da7c). All findings below were proven on live data through the ParanoidX chain (`socks5h://127.0.0.1:10815`).

## Kalshi public API (read-only, no account needed)

- Base: `https://api.elections.kalshi.com/v1`
- `GET /events?status=open&limit=N&with_nested_markets=true` — open events; nested markets available with the flag.
- `GET /markets?tickers=A,B,C` — **requires `tickers`** (comma-separated). `event_ticker=` returns 0 markets. Batch tickers ~20 per request.
- Prices are **integer cents 0–100** (`yes_bid`, `yes_ask`, `no_bid`, `no_ask`, `last_price`). Normalise to [0,1] probabilities. `no_*` fields are often null on thin markets.
- Reference implementation: `godmode-polybot/src/clients/kalshi.py`.

## SOCKS + TLS gotcha (the big one)

- aiohttp resolves DNS **locally** even when traffic goes through a proxy → intercepted/censored resolver gives wrong IP → `SSL CERTIFICATE_VERIFY_FAILED: hostname mismatch`.
- Fix: `aiohttp_socks.ProxyConnector.from_url("socks5://host:port", rdns=True)` — remote DNS.
- `python-socks` does NOT parse the `socks5h://` scheme — normalise to `socks5://` and set `rdns=True` (that's what the `h` means).
- `curl --proxy socks5h://...` works by itself; don't conclude the network is fine because curl passes.

## Polymarket data facts

- Gamma market payloads have **unreliable/absent outcome prices** — real prices must come from order books (best ask/bid) for matched tokens only (small batch, not all 500).
- The native SDK client reads its proxy from `POLYMARKET_PROXY` env var, not `HTTP_PROXY`. Tests without `load_dotenv()` silently return 0 markets.

## Matching discipline (anti-fake-arb)

Naive char-similarity (difflib SequenceMatcher) at threshold 0.6 pairs UNRELATED questions on long texts ("Will Elon Musk visit Mars..." ↔ "Will Donald Trump visit South Korea..." scored 0.605) and fabricates huge fake edges. Required:

1. Similarity threshold ≥0.85 AND
2. Non-empty intersection of meaningful keywords (stopwords stripped: will/the/win/visit/dates-as-words etc.)

Zero matches is often the TRUE answer — cross-platform overlaps are rare. Do not loosen thresholds to "find something"; that manufactures arbitrage that does not exist (the nemotron failure mode).

## Honest architecture

Kalshi side is read-only/simulated (no account/key, dry-run invariant); only the Polymarket side is executable. Mark Kalshi leg `simulated=true` in signal metadata. `validate_signal` re-checks fresh Kalshi bid vs fresh Polymarket ask before execution.

## Test pattern

Mock order books + patch `get_kalshi_client` at the strategy-module level; include an explicit regression test for false-positive matching and for edge-evaporated validation. See `godmode-polybot/tests/test_multi_market.py`.
