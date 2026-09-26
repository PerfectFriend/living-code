# Verified Polymarket Edge Mechanics (with citations)

Collected 2026-08-24 from public empirical research (NOT closed-source alpha).
Github/Reddit "profitable bot" repos are scams (.rar/.exe) — ignore them.

## 1. 5-min BTC/ETH/SOL + Binance order-flow alignment [PROVEN]
- Source: benjamincup (dev.to + substack), n=2833 crypto 5-min markets.
- Raw 4-min leader (no filter): 57.6% win.
- Leader + flow ALIGNMENT (price↑ AND Binance taker buy↑): **70.2%**.
- Leader + flow DIVERGENCE (price↑ but sell pressure): 41.3%.
- By coin: BTC 70.3%/37.7%, ETH 71.5%/37.1%, SOL 68.9%/49.9%.
- Mechanism: wait t=240s, compute price direction + Taker Imbalance
  (buy_vol - sell_vol). Trade YES/NO only when ask <= historical_probability.
- Insight: price alone is incomplete; momentum becomes microstructure only
  when aggressive flow confirms. Execution quality > strategy quality.

## 2. Oracle fair-value arb in late window [HYPOTHESIS, supported]
- Source: alphanume.substack "How Top Polymarket Traders Actually Trade".
- Last 60-90s: underlying BTC move mostly determined, but Polymarket book
  still wide + stale orders. Fair value from Chainlink print at close.
- If fair=.88 and spread .83-.86 → buy asks < .88. Edge in execution.

## 3. Whale / on-chain flow = confirmation, NOT entry [PROVEN behavior]
- Source: alphascope "Whale Tracking & Order Flow".
- All trades on-chain via CTF Exchange contract (Polygon). Trades >$50k =
  whale territory. Use Dune/Polygonscan `OrderFilled`.
- Rules: confirmation not initiation; contrarian only with history;
  time entry on sweep + partial revert; deep book (>$50k/2c) = meaningful.

## 4. Execution quality > strategy [CONSENSUS]
- kresmion "Algorithmic Footprints": TWAP/absorption/ladder flags describe
  STRUCTURE of flow, never direction. Absorption = one-sided flow met
  resting size, price held — descriptive, not a forecast.
- Backtest must model real fills: queue position, partial, slippage,
  latency 300-500ms. Measure expectancy, not win-rate.

## 5. BANNED
- `.rar`/`.exe` "profitable bot" GitHub repos = scam.
- Live trading without SecureClient (invariant `dry_run: true`).
- Claiming "magic indicator wins always" — does not exist.
