# Polymarket Strategy Base (verified edge mechanics)

> Ready-to-use domain knowledge for GodModePolyBot. Full doc also at
> `/home/thomas/projects/godmode-polybot/docs/POLYMARKET_STRATEGY_BASE.md`.
> Compiled 2026-08-25 from public empirical research + code repos.

## Hard truth
**No ready-made "profitable strategy" exists in public access** — trading alpha
is private. What exists: **verified mechanics (edge sources)** + architecture
patterns. Build the bot's signal layer on these, then backtest on owned data.

## Verified mechanics (with sources)

### 1. 5-min BTC + Binance order-flow alignment — [PROVEN]
- Markets: "will BTC be higher/lower in 5 min". Take the 4-min leader, but
  trade ONLY if aggressive Binance taker flow confirms direction.
- **Empirics (benjamincup, n=2833 BTC/ETH/SOL 5-min):**
  - Raw 4-min leader: **57.6%** win
  - Leader + flow alignment: **70.2%** win (BTC 70.3 / ETH 71.5 / SOL 68.9)
  - Leader + flow divergence: **41.3%** win (BTC 37.7 / ETH 37.1 / SOL 49.9)
  - Follow-or-fade: 65.2%
- Signal: price direction at t=240s vs taker imbalance (buyVol−sellVol).
  Align → trade; diverge → filter out. Buy only if ask ≤ historical prob.
- Lesson: price alone is incomplete; momentum becomes microstructure strategy
  only with flow confirmation.

### 2. Oracle fair-value arb in late window — [HYPOTHESIS, justified]
- Last 60–90s: underlying BTC move mostly determined; Polymarket book still
  wide + stale orders. Fair value computed from Chainlink print at window close.
  If fair=.88 and spread .83–.86, sweep asks <.88. Edge in execution + reading
  stale quotes (alphanume).

### 3. Whale / on-chain flow = confirmation, NOT entry — [PROVEN behavior]
- All trades on-chain via CTF Exchange contract on Polygon. `OrderFilled`
  events >$10k notable, >$50k whale, >$100k major (alphascope).
- Use to **confirm** your thesis; don't blindly copy. Contrarian fade works
  only with tracked win-rate history. Thin books (<$5k/2¢) amplify noise.

### 4. Execution quality > strategy quality — [CONSENSUS]
- Bad strategy + elite execution beats great strategy + poor fills.
- Execution must: smart limit placement, cancellation logic, slippage control,
  queue priority, partial fills, latency minimization.
- Backtest with REALISTIC fills (queue, partial, missed, cancellation delay,
  slippage) and 300–500ms latency. Measure **expectancy, not win-rate**.

## BANNED (do not do)
- `.rar`/`.exe` "profitable bot" GitHub repos = scams (passwords in releases,
  no source). Ignore SEO-tag spam repos (`polymarket-arbitrage-bot-*`).
- Live trading without `SecureClient` (invariant `dry_run: true` in this project).
- Declaring "verified"/"RC" on a strategy you have not backtested on owned data
  (the Nemotron failure mode — do NOT repeat).

## Map to GodModePolyBot
| Mechanic | Signal | Core module |
|---|---|---|
| 1 flow-aligned leader | BTC/ETH/SOL 5-min + Binance flow | `strategies/btc_microstructure` (abstract) |
| 2 oracle arb | Chainlink print vs book at t>240s | new `strategies/late_window_arb` |
| 3 whale confirmation | CTF `OrderFilled` via Dune | `clients/` + strategy filter |
| 4 execution | smart limit / queue / slippage | `clients/clob.py` (needs SecureClient) |

Core state (fact): `strategies/base.py` has 4 abstract methods (unimplemented);
`clob.py` live trading is a stub (`NotImplementedError`). Mechanics 1–4 are NOT
yet wired to real execution — that is the main gap before RC.
