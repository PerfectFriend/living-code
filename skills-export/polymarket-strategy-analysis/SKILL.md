# Polymarket Strategy & Live-Signal Analysis

**Status**: Class-level umbrella skill for Polymarket strategy analysis, live-signal watching, and network diagnostics. NOT a narrow one-session skill — designed for ongoing use.

**Trigger**: Use when analysing Polymarket strategies, running live-signal watchers via proxy chains (e.g., ParanoidX VPN1→VPN2→Tor), diagnosing network-connectivity issues, or auditing the gap between "free" public API limits and "live" data requirements.

**What it covers**:
  - /faq: How to obtain and parse Polymarket market data (Gamma API, CLOB Data API) via SOCKS5 proxy.
  - How to distinguish between REST-accessible endpoints and WebSocket-blocked endpoints (DPI indicator).
  - How to build a `live_watcher.py` polling-based signal pipeline (dry-run, no money).
  - How to build a `backtest_engine.py` framework (even if `prices-history` is empty — document why).
  - How to audit the "free vs live" gap (what `prices-history` gives vs what requires paid access).
  - How ParanoidX chain VPN1→VPN2→Tor works as a SOCKS5 exit (10815) and how to verify it (ipify check).
  - How to filter markets by volume + mid-spread to avoid meme-politics-only datasets.
  - How to aggregate nightly watcher results via `aggregate.py`.

**Core dependencies**:
  - Python 3.11+ with `requests`, `websocket-client`, `pyyaml` (optional).
  - ParanoidX node with SOCKS5 exit on port 10815 (VPN1→VPN2→Tor).
  - Polymarket API keys / public access (rate-limited, geoblocked in some networks).

**Class-level notes**:
  - This skill is intentionally broad — it does not guarantee a working "profitable bot" but gives the framework to *diagnose* why one doesn't exist yet, and how to set up the data-collection layer.
  - The `prices-history` endpoint is **known to return empty history** via public API (even through Tor or NL-proxies). This is a documented API limitation, not a bug in the agent.
  - WebSocket on `wss://gamma-api.polymarket.com` is **blocked by the user's network DPI** (seen as `BIGipServer...juegoilegal.es`). Polling via `fetch_market_book()` is the reliable fallback.
  - The `aggregate.py` script is the post-processing layer — it reads `backtest_signals_night.jsonl` and outputs stats (rounds, signals, edge-rate, top markets).

**References**: See `/home/thomas/.hermes/skills/polymarket-strategy-analysis/references/` for session-specific detail, error transcripts, and reproducible scripts.

**Templates**: See `/home/thomas/.hermes/skills/polymarket-strategy-analysis/templates/` for `live_watcher.py` and `aggregate.py` starter files (copy, modify, run).

**Scripts**: See `/home/thomas/.hermes/skills/polymarket-strategy-analysis/scripts/` for the network-diagnosis script (`check_proxy.py`) that verifies SOCKS5 exit IP and Gamma-connectivity.

---

## Session 2026-08-24: Network & Signal Diagnosis

**What was done**:
- Verified SOCKS5 chain `10815` via ParanoidX exits traffic through NL (`144.31.237.76`).
- Confirmed `Gamma REST` (markets, book) works through 10815; `WebSocket` is DPI-blocked.
- Confirmed `prices-history` **always returns empty** through any free channel — this is an API limitation, not an agent bug.
- Built `live_watcher.py` (polling-based, dry-run) that writes `backtest_signals_night.jsonl`.
- Built `aggregate.py` to read that file and output stats (rounds, signals, edge-rate, top markets).
- Built `_top()` selector: picks bids/asks by **max size**, not by price order; filters `mid <= 0.1 or mid >= 0.9 or spread >= 0.05` to exclude meme-politics-on-corners.

**Key files**:
- `/home/thomas/projects/godmode-polybot/src/backtest/client.py` — fetch_active_markets, fetch_price_history, fetch_market_book, _token_ids_for_condition
- `/home/thomas/projects/godmode-polybot/src/backtest/live_watcher.py` — run_watcher, _top
- `/home/thomas/projects/godmode-polybot/src/backtest/engine.py` — baseline_momentum, BacktestReport
- `/home/thomas/projects/godmode-polybot/src/backtest/aggregate.py` — aggregate()
- `/home/thomas/projects/godmode-polybot/docs/POLYMARKET_STRATEGY_BASE.md` — full strategy base
- `/home/thomas/.hermes/skills/polymarket-strategy-analysis/references/` — session notes, API quirks, scripts
- `/home/thomas/.hermes/skills/polymarket-strategy-analysis/templates/` — live_watcher.py.tpl, aggregate.py.tpl
- `/home/thomas/.hermes/skills/polymarket-strategy-analysis/scripts/` — check_proxy.py

**What was NOT achieved** (and why):
- Full backtest on historical data — `prices-history` is empty free of charge, even through Tor/NL. Need paid source.
- WebSocket live-stream — DPI in the user's network blocks `wss://gamma-api.polymarket.com`; fallback is polling via `fetch_market_book()`.
- Signal on current top markets — they are all meme-politics (mid~0.0485), filtered out by `mid <= 0.1 or mid >= 0.9`. To get signals, need either (a) different market types (crypto 5-min, sport), or (b) remove the mid filter and accept "edge" on meme-finales.

**How to run** (one-liner, after dependencies installed):
```bash
POLYMARKET_PROXY="socks5h://127.0.0.1:10815" POLYMARKET_POLL_INTERVAL="30" \
  POLYMARKET_MIN_VOLUME="50000" POLYMARKET_SIGNAL_LOG="backtest_signals.jsonl" \
  uv run python -m src.backtest.live_watcher 50 0 > /tmp/watcher.log 2>&1 &
```
This launches the watcher in the background, polling every 30s, filtering by min_vol=50000, writing to `backtest_signals.jsonl`.

**How to aggregate**:
```bash
uv run python -m src.backtest.aggregate backtest_signals.jsonl
```
Outputs: rounds, total signals, edge-rate, top markets by edge count, avg mid/spread by market.

**References in this skill**:
- `/home/thomas/.hermes/skills/polymarket-strategy-analysis/references/network_audit.md` — SOCKS5 exit IP check, Gamma-connectivity test.
- `/home/thomas/.hermes/skills/polymarket-strategy-analysis/references/api_quirks.md` — Gamma vs CLOB endpoints, conditionId vs token_id, fidelity values.
- `/home/thomas/.hermes/skills/polymarket-strategy-analysis/aggregate.py` — the aggregation script itself (also a template).

---

**Class**: polymarket-strategy-analysis  
**Version**: 2026-08-24 (session-embedded)  
**Author**: GodModePolyBot / user session  
**Status**: class-level umbrella (ongoing). NOT a one-off skill.