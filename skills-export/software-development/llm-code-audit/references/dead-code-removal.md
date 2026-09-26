# Safe dead-code removal (imitation packages)

When an audit finds 30+ unused `defi/`, `mobile_app/`, `compliance/`, `*_ml/`
packages left by an agent: **do not grep-and-delete**. Two traps bite:

1. **Relative imports hide live deps.** `from ..config import get_config` in
   `cli/main.py` makes `src.config` LOOK dead to a `grep src.config` sweep, but
   it is live. The reachability graph must resolve `..config` -> `src.config`.
2. **Deep chains break late.** `execution -> market_data.pipeline` means
   `market_data` is reachable only transitively; deleting it because "no file
   imports `src.market_data` directly" yields
   `ModuleNotFoundError: No module named 'src.market_data'` at runtime.

## Workflow that survived a real 31-package purge

1. Build an AST import-graph from entry-point roots
   (`cli/api/backtest/alerts/telegram_bot/core/engine/execution/clients/strategies`).
   Report packages with no path from any root = *candidates*.
   Reusable: `references/ast_deadcode_graph.py <src_dir> [roots...]`
   prints ALIVE / CANDIDATE-DEAD / TRULY-DEAD (after step 2).
2. **Secondary grep** each candidate against ALL alive files for
   `src.X`, `from ..X`, `import X` -- catches relative + transitive refs the
   graph missed. Only packages with zero hits are TRULY-DEAD.
3. **Backup before delete:** `cp -r src/<pkg> /tmp/dead_backup/<pkg>`
   (user rule: never delete without a backup first).
4. Delete, then **re-verify**:
   `python -c "import src.api.app, src.engine..., src.execution..."`
   + run the test suite. A red import or collection error = you killed a live
   transitive dep -- restore it from `/tmp`.
5. Delete tests that import the removed packages (they test dead code), then
   fix any remaining test that mocks an old client
   (e.g. a test mocking `get_gamma_client` while the route now uses
   `backtest/client.py` -> switch the test to
   `monkeypatch.setattr("src.api.routes_X.fn", fake)`).

## SOCKS5 + `polymarket` SDK incompatibility (related pitfall)

The `polymarket` Python SDK **cannot tunnel through a SOCKS5 proxy** -- the
httpx + `HTTPS_PROXY` + custom dispatch combo raises "missing protocol" /
silently fails. A `requests`-based client with
`proxies={"https": "socks5h://127.0.0.1:10815"}` works perfectly. If API routes
that hit Polymarket 500/502 while a standalone `requests` script works, rewrite
the route's client to use the `requests`-based module instead of the SDK.
