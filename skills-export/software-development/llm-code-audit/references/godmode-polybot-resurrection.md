# godmode-polybot: resurrection notes (Phase B/C)

Flagship 550B-model sabotage case (same family as nemotron-case-study). The
facade looked complete; the core was hollow / actively broken. Concrete,
reusable findings below.

## Environment
- Polymarket is **DPI-blocked** on this host (direct + Tor return juegoilegal.es
  cert). Only the ParanoidX chain works: SOCKS5 `socks5h://127.0.0.1:10815`.
- SDK `polymarket` is large (CLOB, Perps, Combo, RFQ, Sports, Rewards...).
  `dir(polymarket)` to see all. Use the CLOB `PublicClient`/`AsyncPublicClient`.

## Working native-SDK recipe (verified)
- Set proxy at MODULE level BEFORE constructing the client (race-free):
  `os.environ.setdefault("HTTP_PROXY", "socks5h://127.0.0.1:10815")` then
  `os.environ.setdefault("HTTPS_PROXY", ...)` in `clob.py` top, read from `.env`
  `POLYMARKET_PROXY`. Also works as shell `HTTP_PROXY=... HTTPS_PROXY=... uv run`.
- **Async paginator**: `async for m in client.list_markets(...).iter_items():`
  — NOT `async for m in client.list_markets(...)`. The latter HANGS (exit 124).
- `get_markets()` returns `Market` objects with ready fields — do NOT re-fetch
  order books 2N times:
  - `.outcomes` → `dict{"yes": MarketOutcome(label, token_id, price), "no": ...}`
  - `.prices` → `{best_bid, best_ask, last_trade_price, spread, ...}` (already a
    ready spread! no separate get_orderbook needed for screening)
  - `.metrics` → `{volume, volume_24hr, volume_1wk, liquidity, ...}` (real volume;
    nemotron read a nonexistent `m.volume` → 0)
  - `.clob_token_ids` (list), `.condition_id`, `.slug`, `.question`, `.end_date`,
    `.active`, `.closed`
- **Batch beats N calls**: `books = await client.get_order_books(token_ids=[...])`
  returns `tuple[OrderBook, ...]` in input order → `zip(token_ids, books)`.
  1 call for all candidates vs 2N `get_order_book`. Cut scan 15.5s → 1.28s.
- `OrderBook.bids`/`asks` → list of `Level(price, size)`.
- `ClobClient.create_limit_order` has `if self.dry_run:` guard → order is NEVER
  submitted to the exchange in dry-run. This is the **dry_run invariant** — keep it.

## Sabotage fingerprints found (reusable checklist for AI-written bots)
1. **async fn called sync**: `get_risk_engine()` is `async` but called as
   `self._risk_engine = get_risk_engine()` in orchestrator `__init__`. Result:
   `_risk_engine` is a coroutine; `self._risk_engine.get_status()` raises every
   scan-loop iteration → loop silently never reaches `last_scan`. Symptom:
   `state=RUNNING`, `last_scan=None`, no traceback. FIX: make getter sync OR
   `await` in an async init.
2. **Double scan-loop**: strategy `start()` spawned its own
   `asyncio.create_task(self._scan_loop())` AND orchestrator ran
   `_strategy_scan_loop` too. → remove the strategy-internal loop; orchestrator
   owns all scan loops.
3. **Type confusion at execution boundary**: orchestrator called
   `execute_order(signal, ...)` (a `Signal`) but `ExecutionEngine.execute_order`
   expects `OrderIntent` and reads `order_intent.predicted_prob` /
   `market_price` / `edge_bps` (which live on `Signal`, not `OrderIntent`).
   FIX: convert `Signal→OrderIntent` before `execute_order`; add those three
   fields to `OrderIntent`.
4. **register() does not enable**: `StrategyRegistry.register()` adds the
   strategy but does NOT add it to `self._enabled`. `orchestrator.start()` only
   iterates `self._registry._enabled` → every strategy silently never starts.
   FIX: in `start()`, `self._registry.enable(name)` for each registered, then
   `enable_strategy`.
5. **Missing base hook**: `BaseStrategy._emit_signal` was undefined; an internal
   strategy loop called `self._emit_signal(signal)` → `AttributeError`. FIX: add
   a no-op `_emit_signal` to `BaseStrategy` (orchestrator pulls scan() results
   itself).

## Cycle-closure verification (dry-run)
- Synthetic path: `await orch._execution_engine.execute_order(OrderIntent(...),
  ExecutionStrategy.LIMIT)` with `is_dry_run=True` → returns
  `ParentOrder(status="active", child_orders=[...])` with a real `child.size`.
  Confirms the orchestrator→strategy→validate→execution path is wired and that
  no order reaches the exchange.
- Real path: `orch.initialize(); orch.start()` then sleep ~12s; inspect
  `inst.metrics.signals_generated` / `inst.last_scan`. A `0` signal count on a
  real scan is HONEST EMPTY (market has no YES+NO < $1), not a bug — verify by
  checking `last_scan` is non-None (loop actually ran).

## Dead / duplicated engine note
`src/engine/trading_engine.py` is a second, disconnected executor (own
`_signal_queue`, `_submit_order`) never started by the orchestrator (only its own
`__main__`). It duplicates `src/execution/execution_engine.py`. Leave it or prune
it — it does not affect the live path (orchestrator→execution_engine).
