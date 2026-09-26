---
name: polymarket-trading-bot
description: Polymarket bot API gotchas, backtest limits, strategy base.
trigger: User mentions Polymarket, prediction-market bot, GodModePolyBot, CLOB/Gamma API, prices-history, or backtesting Polymarket strategies.
---

# Polymarket Trading Bot Development

## Overview
Polymarket = binary prediction-market exchange on Polygon (USDC). Contract price = probability (0..1), YES+NO=$1. Trading = buy YES/NO below fair value. This skill is the **engineering + backtest** layer; strategy fundamentals live in `references/strategy-base.md`. Companion API-endpoint reference: `research/polymarket` skill.

## Critical API gotchas (verified 2026-08-25 — saves hours)
Full detail in `references/api-gotchas.md`. Headlines:
- **`prices-history` requires `market=<numeric clobTokenId>`** (from Gamma's `clobTokenIds`). Passing a **conditionId** returns HTTP 200 with EMPTY history — a silent trap that looks like "no data". Resolve conditionId → YES token via Gamma first. (CORRECTED 2026-08-25 evening: earlier claim "public prices-history is always empty / needs paid source" was an artifact of this exact bug — with the right tokenId, live markets return hundreds of points via `interval=1d`.)
- **Geoblock**: `gamma-api.polymarket.com` / `clob.polymarket.com` resolve to a Spanish gov cert (`*.juegoilegal.es`) on many networks — direct TLS fails. On the ParanoidX box use the ParanoidX chain SOCKS5 (`socks5h://127.0.0.1:10815`, exit NL). Tor 9050 alone is intercepted for Polymarket.
- `requests` needs `requests[socks]` (PySocks) for SOCKS proxies — else "Missing dependencies for SOCKS support".
- Gamma `markets` returns `clobTokenIds` as a JSON-encoded **string** (`'["...","..."]'`), not a list. Normalize with `json.loads`.

## WebSocket через цепь (проверено 2026-08-26)

- `wss://clob.polymarket.com/ws` — **мёртвый URL** (404 на handshake). Правильный: `wss://ws-subscriptions-clob.polymarket.com/ws/market`.
- websockets>=14 умеет SOCKS нативно: `websockets.connect(url, proxy="socks5://127.0.0.1:10815")` (нормализовать socks5h→socks5; remote DNS включён по умолчанию). Не нужен python-socks вручную.
- Fail-closed: без POLYMARKET_PROXY клиент обязан ОТКАЗЫВАТЬСЯ открывать прямое WS — на этом хосте прямое соединение = перехватчик (juegoilegal).
- Подписка market-канала требует `assets_ids` (token ids), не conditionIds.

## Backtest reality
Free history IS usable per-token (see fix above) but depth/quality varies by
market; long-dated markets give dense data, short 5-min ones may be thin.
Honest options:
1. **Live signal watcher**: subscribe to live prices, count signal fires — no execution.
2. **Per-token prices-history backtest** (`src/backtest/engine.py` in GodModePolyBot): baseline momentum with slippage (1c each side) + platform fee (1.5% of win), metrics: win_rate, expectancy, max_drawdown, profit_factor. CLI: `uv run python -m src.cli.main backtest --limit N`.

## dry_run invariant (GodModePolyBot)
`src/clients/clob.py` raises `NotImplementedError("Live trading requires SecureClient")` — bot is **dry-run only** by design. Live trading needs: EVM wallet on Polygon + USDC(Polygon) + CLOB API key (signed via wallet, not username/password) + VPN. Do NOT enable live until the user explicitly funds and approves.

## Ecosystem map: open-source bots & platforms (scanned 2026-08-26)

Useful when extending GodModePolyBot or comparing approaches. Full notes in the vault textbook (`7-Free-Polymarket-Bots-lumxss.md`, `AgenticTrading Agentic Trading Lab.md`, `RoboTrading & AI Agents — Полный Курс.md`).

**Bot repos (from lumxss/@bkdgiffug digest, 2026-08-25):**
- `ent0n29/polybot` (955⭐ Java) — reverse-engineered Polymarket strategies + HFT infra. Competitor analysis source.
- `HarrierOnChain/Prediction-Markets-Trading-Bot-Toolkits` (416⭐ Rust) — 10 strategies on one execution core; Poly↔Kalshi arb, copy-trading, whale tracking, market-making.
- `alsk1992/CloddsBot` (749⭐ TS) — 118 strategies, VaR/CVaR/Kelly/circuit-breaker risk engine (already our risk-engine reference).
- `yangyuan-zhen/PolyWeather` (281⭐ Python) — weather-market quant (METAR/forecast feeds); weather = less efficient niche.
- Also: `lihanyu81/polymarket_lp_tool` (LP/market-making), `MrFadiAi/Polymarket-bot` (553⭐), `AruneshDev` Kalshi weather model.

**Platform: Open-Finance-Lab/AgenticTrading (393⭐, NeurIPS 2025)** — "Agentic Trading Lab": FastAPI dashboard + AgentRunner SDK (`agentictrading` on PyPI) + FinAgent multi-agent orchestration (DAG planner → agent pools; MCP/A2A). Borrowable patterns for GodModePolyBot: `ExecutionBackend` ABC seam (backtest/paper/live behind one interface — mirrors our dry_run SecureClient seam), runs/steps/decisions protocol v2 with typed envelopes, leaderboard/baseline benchmarking. Gotcha: their PaperBackend is a stub and orchestration/ is not wired to the dashboard (hardcoded conda paths) — treat as pattern source, not drop-in.

## Pitfalls
- Don't confuse vless-REALITY **inbound** ports (ParanoidX node holds 10812/10813 as *incoming* tunnels) with a SOCKS5 **exit**. Tor on 9050/9150 is the SOCKS5 exit.
- Don't modify the live ParanoidX node (`/home/thomas/ParanoidX`) — serves real clients + monitor. For experiments run an **isolated** xray on a separate port (e.g. 10808) from the same subscription.
- Public v2ray dump repos (githubmirror/*.txt, 12k servers) are flaky/scammy — use the user's private subscription for finance.
- On Linux, v2rayNG is Android/Windows only — use `xray-core` binary. See `vpn-subscription-management` skill.

## References
- `references/api-gotchas.md` — endpoint-by-endpoint CLOB/Gamma notes, tokenId-vs-conditionId, geoblock cert, Tor/proxy + xray SOCKS5 setup.
- `references/strategy-base.md` — verified edge mechanics (5-min BTC + Binance flow 70.2% n=2833; oracle fair-value arb; whale confirmation; execution>strategy), sources, BANNED practices.
- `references/telegram-bot-live-run.md` — live run recipe: .env vars (port 3888!), start order, HTTP_PROXY leak fixes (trust_env=False, NO_PROXY, crash-loop), dashboard/landing auth, strategy enable wiring.
- `references/post-compaction-resume.md` — discipline for returning to a multi-agent project after a context-compaction handoff: `git status` over summary, re-read before re-do, commit-per-file, "done" requires an actual hash on disk.
- `references/godmode-polybot-networking-pitfalls.md` — aiohttp/httpx proxy semantics on the ParanoidX chain, Kalshi API, PM↔Kalshi matching thresholds.
- `references/kurilka-multi-agent-journal.md` — «Курилка» multi-agent journal: file location (vault + symlink), Matrix dialect, charter, PX-APP-DELIVERY v1.1 pipeline.
