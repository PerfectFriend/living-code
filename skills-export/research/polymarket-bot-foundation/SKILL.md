---
name: polymarket-bot-foundation
version: 1
author: hermes
license: MIT
description: Polymarket bot VPN-chain access and backtest patterns.
trigger: User mentions Polymarket, prediction-market bot, crypto Up/Down 5-min, order-flow alignment, backtest.
metadata:
  hermes:
    tags: [polymarket, prediction-market, trading-bot, backtest, vpn-chain]
    related_skills: [vpn-subscription-management, textbook-learning-pipeline]
---

# Polymarket Bot Foundation

## When to Use
Use when building, backtesting, or verifying a Polymarket prediction-market bot
or trading strategy — especially under a geoblocked/interception-affected
network, or when the user demands honest readiness (no fake "RC") claims.

# Polymarket Bot Foundation

Build a Polymarket trading/analysis bot the HONEST way: real network access,
real data limits, real backtest — no fake "RC1" claims (see Pitfalls).

## Core facts (verified 2026-08-24)

- Polymarket = binary prediction markets on USDC (Polygon). Price = probability.
  `YES + NO = $1.00`. Resolve via Chainlink Data Streams oracle print.
- Public APIs (NO key needed for read): Gamma API (`gamma-api.polymarket.com`),
  CLOB (`clob.polymarket.com` — book, prices-history).
- `prices-history` REQUIRES param `market=<conditionId>` (NOT token_id, NOT
  market-id). fidelity=2 → 1-minute bars.
- **`prices-history` is EMPTY on the public API** (both active and closed
  markets, with/without date ranges). Deep history of completed 5-min markets
  is NOT free. Classic history-based backtest is impossible without a paid
  source (Dune / price atlases).
- WebSocket to Gamma/CLOB is **DPI-intercepted by some providers** even through
  a VPN chain (handshake returns `BIGipServer...juegoilegal.es`). REST works,
  WS does not → use **polling**, not live WS.

## Network access (geoblock reality)

- Polymarket is geoblocked; direct + Tor + system-Tor often hit a provider
  cert-interception (`*.juegoilegal.es`, Spanish regulator). `curl`/requests
  may show `HTTP 200` but it's the interceptor, not real Polymarket — a
  WebSocket attempt reveals the truth (`certificate verify failed`).
- Working path: a **multi-hop VPN chain** (VPN1→VPN2→Tor, NL-exit) that
  encrypts end-to-end so the interceptor is bypassed. Example: ParanoidX
  chain → SOCKS5 `127.0.0.1:10815`, external IP `144.31.237.76` (NL).
- Through such a chain: REST Gamma/CLOB `HTTP 200` with REAL data. WS still
  intercepted (use polling). `prices-history` still empty (API limit, not net).

## Honest backtest design

- No free history → cannot validate the `70.2%` flow-alignment win-rate
  (benjamincup, n=2833) on our own data. State this; do NOT claim verified.
- Live-signal watcher (polling `book` every Ns, dry-run) IS feasible and
  proves the bot sees real markets/orderbooks. Count signals, don't trade.
- Top markets by volume are often "meme-politics" (LeBron/Oprah/Jesus) with
  sparse books (bids 0.001–0.048, asks 0.049–0.999) → mid non-informative.
  Filter to dense books (narrow spread, mid in 0.1–0.9) for real edges.
- `src/backtest/` pattern: `client.py` (REST via proxy env `POLYMARKET_PROXY`),
  `live_watcher.py` (polling signals, dry-run, writes jsonl), `aggregate.py`
  (stats), `flow.py` (Binance-flow stub — needs source), `engine.py` (history
  backtest, documents empty-history limit).

## Pitfalls

- **NEVER declare "RC" / "done" on a facade.** Prior dev (Nemotron) tagged
  `RC1` while core had `NotImplementedError`/`@abstractmethod` and live trading
  was stubbed. Verify real state (grep NotImplemented, count tests, check
  docker-compose vs actual API) before any readiness claim.
- Don't trust a `HTTP 200` from curl/requests as "Polymarket works" — verify
  it's not the interceptor. Use WS or check the cert/SNI.
- `.rar`/`.exe` "profitable bot" GitHub repos = scam. Ignore.
- Live trading requires a wallet + USDC on Polygon + CLOB API key (wallet
  signature). Keep `dry_run: true` until explicit user OK + their wallet.
- `src/clients/clob.py` raises `NotImplementedError("Live trading requires
  SecureClient")` — that's CORRECT (dry-run only). Don't "fix" it prematurely.

## References
- `references/strategy-base.md` — verified edge mechanics (alignment 70.2%, whale confirmation, execution > strategy) with citations.
- `references/network-access.md` — chain setup, interceptor fingerprint, proxy-env wiring for the backtest client.
- **[trading-research](trading-research/SKILL.md)** — class-level skill for analyzing trading/AI-agent GitHub repos: architecture extraction, quality checklist, integration mapping. Includes `templates/repo-analysis-template.md` and quality check from `polymarket-bot-foundation`.
