# Cross-Exchange Clients Through the ParanoidX SOCKS Chain (Kalshi case study)

Session-proven patterns from implementing a read-only Kalshi client and a
cross-platform arbitrage strategy (Polymarket <-> Kalshi) in godmode-polybot.
All traffic goes through `socks5h://127.0.0.1:10815` (VPN1→VPN2→Tor).

## Networking through the chain

1. **aiohttp ignores HTTP_PROXY/HTTPS_PROXY env by default** and does local
   DNS even over SOCKS → TLS fails with
   `CERTIFICATE_VERIFY_FAILED: Hostname mismatch` because the local resolver
   returns the provider's interception IP. Fix:
   `aiohttp_socks.ProxyConnector.from_url(url, rdns=True)` (remote DNS).
2. **python-socks rejects the `socks5h://` scheme** (`Invalid scheme component`).
   Normalise: `url.replace("socks5h", "socks5")` then pass `rdns=True` — that
   flag is what gives the remote-DNS behaviour of `socks5h`, not the scheme.
3. **curl works where Python libs fail**: `curl --proxy socks5h://...` resolves
   DNS remotely out of the box. Use it as the ground-truth probe to separate
   "chain broken" from "my client misconfigured".
4. **Env var plumbing**: this project's ClobClient reads `POLYMARKET_PROXY`
   from `.env` — tests must call `dotenv.load_dotenv()` or they silently hit
   the intercepted direct route and return 0 markets (looks like a network
   outage, is actually missing dotenv).
5. Diagnose chain vs target: port check `/dev/tcp/127.0.0.1/10815`, plain site
   through chain (`api.ipify.org`), then target host. Transient gamma timeouts
   resolved on retry — retry pattern beats concluding the chain is down.

## Kalshi API facts (verified live)

- Public read-only, no key needed for market data.
- `GET /v1/events?status=open&limit=N&with_nested_markets=true|false`.
  `/v1/markets` requires `tickers=` (comma list); filtering by event/series
  ticker alone returns count 0.
- Prices are integer **cents** (0–100) in fields yes_bid/yes_ask/no_bid/
  no_ask/last_price/volume. Normalise cents/100 → [0,1] probability once,
  at the client boundary.

## Cross-platform arbitrage design lessons

- **False-positive matching is the main hazard.** difflib SequenceMatcher on
  long questions pairs unrelated markets ("Elon Musk visit Mars" ↔ "Trump
  visit South Korea" scored 0.60 and fabricated a fake 9000 bps edge).
  Require BOTH: similarity ≥ 0.85 AND non-empty intersection of meaningful
  keywords (stopword-filtered words > 2 chars). Verified: strict mode gives
  0 matches when no real overlap exists — silence is correct behaviour.
- **Don't trust Gamma `outcome_prices`** — comes back None/empty on market
  lists. Get Polymarket prices from live orderbooks (`get_order_books`),
  best ask for buys; NO ask can be derived as `1 - yes_bid` if the NO book
  is missing. Fetch books only for text-matched pairs (a handful), never all
  500 markets.
- **Honest asymmetry**: only the Polymarket side is executable (no Kalshi
  account/key); mark the Kalshi leg `simulated=true` in signal metadata and
  keep dry_run invariant intact. validate_signal must re-check fresh Kalshi
  bid vs fresh PM ask before execution — edges evaporate between scan and fill.

## Testing pattern

Unit-test the whole path with mocked books + patched kalshi client
(`unittest.mock.AsyncMock`): match → edge → signal → revalidation true/false.
Include an explicit regression test for the false-match pair. Live smoke test
separately with `min_edge_bps=1` to inspect real spreads without emitting
signals.