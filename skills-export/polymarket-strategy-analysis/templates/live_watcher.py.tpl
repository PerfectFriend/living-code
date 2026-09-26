# live_watcher.py.template

## Description
Polling-based live-signal watcher for Polymarket markets via SOCKS5 proxy (ParanoidX chain).
Dry-run: no money changes hands. Signals are logged to a JSONL file for later aggregation.

## Configuration
- `POLYMARKET_PROXY`: SOCKS5 proxy address (default: `socks5h://127.0.0.1:10815`)
- `POLYMARKET_POLL_INTERVAL`: seconds between polls (default: `30`)
- `POLYMARKET_MIN_VOLUME`: minimum 24h volume to consider a market (default: `50000`)
- `POLYMARKET_SIGNAL_LOG`: path to output JSONL file (default: `backtest_signals.jsonl`)

## How it works
1. `fetch_active_markets(limit=N, min_volume=V)` — gets N markets with volume ≥ V via proxy
2. For each market, `fetch_market_book(conditionId)` — gets the orderbook
3. `_top(book)` — extracts best_bid, best_ask, mid, spread by picking bids/asks with max size
4. Filters: `mid <= 0.1 or mid >= 0.9 or spread >= 0.05` → skip meme-politics-on-corners
5. If passed: signal = `"EDGE"`, record `{ts, round, market, mid, spread, signal}`
6. Every `POLL_INTERVAL` seconds, loop continues; if `rounds` limit set, stop after N rounds

## Output file format (JSONL)
Each line is a JSON object:
```json
{"ts": "2026-08-24T20:33:59.693710+00:00", "round": 3, "market": "Will the US confirm that aliens exist before 2027?", "mid": 0.5, "spread": 0.998, "signal": "HOLD"}
```
- `ts`: ISO-8601 UTC timestamp
- `round`: monotonically increasing counter
- `market`: truncated question title
- `mid`: (best_bid + best_ask) / 2
- `spread`: best_ask - best_bid
- `signal`: `"EDGE"` or `"HOLD"`

## Aggregation (post-run)
Run:
```bash
uv run python -m src.backtest.aggregate backtest_signals.jsonl
```
Outputs:
- `rounds`: number of poll cycles completed
- `signals_total`: total signals logged
- `edges_total`: count of `"EDGE"` signals
- `edge_rate`: `edges_total / signals_total`
- `top_edge_markets`: top N markets by edge count
- `avg_mid_by_market`: average mid per market

## Troubleshooting
- **No signals logged**: check `POLYMARKET_MIN_VOLUME` (raise it), check `POLYMARKET_PROXY` is alive (see `network_audit.md`).
- **All signals are `"HOLD"`**: the `mid` filter (`mid <= 0.1 or mid >= 0.9`) is filtering them out. Lower it or remove it.
- **Connection refused / Gamma 503**: ParanoidX chain is down; check SOCKS5 proxy status.
- **WebSocket errors**: expected — DPI blocks WS; use polling instead.

## Version & Authors
- Version: 2026-08-24 (session-embedded)
- Author: GodModePolyBot / user session
- Skill: `polymarket-strategy-analysis`