# aggregate.py.template

## Description
Aggregate live-watcher JSONL output into statistics.

## Usage
```bash
uv run python -m src.backtest.aggregate backtest_signals.jsonl
```

## Output
- `rounds`: number of poll cycles completed
- `signals_total`: total signals logged
- `edges_total`: count of `"EDGE"` signals
- `edge_rate`: `edges_total / signals_total`
- `top_edge_markets`: top N markets by edge count
- `avg_mid_by_market`: average mid per market

## Post-run interpretation
- If `edge_rate` is very low (e.g., < 0.1), the mid/spread filter is too strict, or the market set doesn't contain "good" markets.
- If `signals_total` is 0, check `POLYMARKET_MIN_VOLUME` and `POLYMARKET_PROXY` connectivity (see `network_audit.md`).
- If `edge_rate` is high but signals are all on meme-politics markets, consider removing the `mid` filter or switching to crypto/sport markets.

## Template code
```python
import json
import sys
from collections import Counter, defaultdict

def aggregate(path):
    rounds = set()
    total = 0
    edges = 0
    edge_by_market = Counter()
    mid_sum = defaultdict(float)
    mid_cnt = defaultdict(int)
    spread_sum = defaultdict(float)

    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            total += 1
            rounds.add(r.get("round"))
            m = r.get("market", "?")
            mid = r.get("mid", 0.0)
            sp = r.get("spread", 0.0)
            mid_sum[m] += mid
            mid_cnt[m] += 1
            spread_sum[m] += sp
            if r.get("signal") == "EDGE":
                edges += 1
                edge_by_market[m] += 1

    rep = {
        "rounds": len(rounds),
        "signals_total": total,
        "edges_total": edges,
        "edge_rate": (edges / total) if total else 0.0,
        "top_edge_markets": edge_by_market.most_common(10),
        "avg_mid_by_market": {
            m: round(mid_sum[m] / mid_cnt[m], 4) for m in mid_cnt
        },
    }
    return rep


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "backtest_signals.jsonl"
    rep = aggregate(path)
    print(f"Раундов: {rep['rounds']}")
    print(f"Сигналов всего: {rep['signals_total']}")
    print(f"EDGE-сигналов: {rep['edges_total']} ({rep['edge_rate']:.1%})")
    for m, c in rep["top_edge_markets"]:
        print(f"  {c:4d}  {m[:55]}")
```