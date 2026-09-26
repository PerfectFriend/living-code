# Modern polymarket Python SDK — verified patterns (2026-08-26)

Companion to SKILL.md. Code here is confirmed working against the current
`polymarket` PyPI package + the ParanoidX SOCKS5 chain on this host.

## Client + proxy (CRITICAL)
Polymarket is MITM'd on direct access (provider cert `*.juegoilegal.es`), so ALL
traffic goes through the ParanoidX SOCKS5 chain: `socks5h://127.0.0.1:10815`
(vpn1→vpn2→socks→tor, fail-closed). The `polymarket` SDK (httpx-based) honors
`HTTP_PROXY`/`HTTPS_PROXY` env vars automatically.

GOTCHA: pydantic `BaseSettings` loads `.env` **lazily** (on first `get_config()`),
which is TOO LATE if your client module reads the proxy at import time → a
proxy-less SDK singleton gets cached and every call times out to juegoilegal.es.
Set the proxy env BEFORE any SDK client is instantiated:

```python
import os
from pathlib import Path

def _load_dotenv_proxy():
    if os.environ.get("POLYMARKET_PROXY"):
        return
    for cand in (Path(".env"),
                 Path(__file__).resolve().parent.parent.parent / ".env"):
        if not cand.exists():
            continue
        for line in open(cand):
            line = line.strip()
            if line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            if k.strip() == "POLYMARKET_PROXY":
                os.environ.setdefault("POLYMARKET_PROXY", v.strip().strip('"').strip("'"))
                return

_load_dotenv_proxy()
_P = os.environ.get("POLYMARKET_PROXY")
if _P:
    for var in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
        os.environ.setdefault(var, _P)
```
Add `POLYMARKET_PROXY=socks5h://127.0.0.1:10815` to `.env` (local-only address,
not a secret). Verified: `get_markets(5)` returns 5 real markets in ~0.3s through
this path; direct (no proxy) returns HTTP 000 instantly.

## Correct SDK API (current `polymarket` package)
```python
from polymarket import AsyncPublicClient, PublicClient

# ASYNC client -> async for over the paginator
c = AsyncPublicClient()                      # reads HTTP_PROXY from env
pag = c.list_markets(closed=False, page_size=100)
async for m in pag.iter_items():             # NOT await pag; NOT for pag
    ...

# SYNC client -> plain for
c = PublicClient()
for m in c.list_markets(page_size=100).iter_items():
    ...
```
`list_markets(...)` returns a **Paginator**. `iter_items()` is a generator:
`async for` for the async client, `for` for the sync client. Awaiting it or
`for`-ing an async client both raise `TypeError`. There is NO `get_markets()` or
`get_orderbook()` method on the client — those names (used by the previous
"nemotron" code) do not exist and crash.

### Market model fields (NOT what the old code assumed)
- No `clob_token_ids` / `tokens` attribute.
- Token IDs live in `m.outcomes` -> dict `{"yes": {"token_id": "0x..", "price": Decimal}, "no": {...}}`.
- Volume/liquidity are in `m.metrics` -> `metrics.volume`, `metrics.liquidity`
  (NOT `m.volume` / `m.liquidity`).
- `m.prices` already carries `best_bid`/`best_ask`/`spread` (live, no extra call).

```python
def token_ids(m):
    oc = getattr(m, "outcomes", None)
    if isinstance(oc, str):
        import json; oc = json.loads(oc)
    if isinstance(oc, dict):
        return [str(v["token_id"]) for v in oc.values()
                if isinstance(v, dict) and v.get("token_id")]
    return []

def vol_liq(m):
    mt = getattr(m, "metrics", None)
    if isinstance(mt, dict):
        return float(mt.get("volume", 0) or 0), float(mt.get("liquidity", 0) or 0)
    return 0.0, 0.0
```

### Order book
```python
book = await c.get_order_book(token_id="0x..")   # NOT get_orderbook
# book.bids / book.asks are tuples of OrderBookLevel(price=Decimal, size=Decimal)
def levels(b):
    return [{"price": float(x.price), "size": float(x.size)} for x in b]
```

## GodModePolyBot strategy-registration pitfalls (verified 2026-08-26)
- `src/strategies/__init__.py` MUST call `initialize_strategies()` at import,
  else the registry is empty and the orchestrator reports 0 strategies.
- Several strategies are **abstract skeletons** missing `validate_signal`:
  `btc_microstructure`, `weather_ensemble`, `sports_microstructure`,
  `cross_platform_arb`, `policy_event`. Instantiating them raises
  `TypeError: Can't instantiate abstract class`. Wrap each registration in
  `try/except TypeError` so the working strategies still load.
- **Working & real** (scans through the chain): `bundle_arb` — 30 binary markets
  took ~15s (60 orderbook calls). 0 signals == market genuinely has no arb, not
  a bug. `news_niche` is alive but its news-source pipeline is empty -> 0 signals.
- `config.py` must declare `StrategiesConfig` fields for every strategy the
  registry references (`weather_ensemble`, `sports_microstructure`,
  `cross_platform_arb`, `policy_event`), or `config.strategies.X` raises
  AttributeError. The SDK config classes were missing in the broken revision.
