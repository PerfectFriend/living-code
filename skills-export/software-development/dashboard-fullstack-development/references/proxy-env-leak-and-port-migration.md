# Proxy Env Leak & Port Migration (GodModePolyBot, Aug 2026)

Two recurring classes of bug hit the polybot dashboard/bot stack. Both are
generic to "trading core + local API + Telegram bot in one process".

## Class 1: HTTP_PROXY leaks across components

**Symptom**: local API calls from the bot fail with `Server disconnected
without sending a response`; Telegram polling dies with unhandled
`telegram.error.TimedOut`.

**Root cause**: a trading-core module (e.g. `src/clients/clob.py`) does
`os.environ.setdefault("HTTP_PROXY", "socks5h://127.0.0.1:10815")` at import
time — process-wide. Every other httpx client in the process inherits it:
- Bot → `http://127.0.0.1:PORT` gets routed through the Tor chain → dead.
- python-telegram-bot → `api.telegram.org` through chain → TimedOut on hiccups.

**Fixes (apply all)**:
1. API client for localhost: `httpx.AsyncClient(..., trust_env=False)`.
2. In bot startup: `NO_PROXY` pinning before building the app:
   `os.environ["NO_PROXY"] = "api.telegram.org,127.0.0.1,localhost"` (append).
3. Wrap `run_polling()` in a restart-on-crash loop with backoff so transient
   network errors never kill the bot permanently.

A single retry on `RemoteProtocolError` treats the symptom only — find who
exports the proxy env var first.

## Class 2: Port migration must be total

Browser-blocked ports (e.g. 6666, IRC legacy) force migration. Scan free
candidates with `/dev/tcp` probes; verify not in Chrome's blocked list.

Migration checklist (miss one = mystery failures):
- `.env` (`GODMODE_API_BASE`)
- CLI defaults (`--port`, `--api-base`)
- server entrypoint default
- bot handler texts that print URLs
- `web/src/config.ts` source AND **built bundle** (`web/dist/assets/*.js`
  — sed-replace there too if not rebuilding)
- docs/plans mentioning the old port

Note: grep for `6666` matches minified float literals (`0.6666...`) — filter
with `grep -v node_modules | grep -v .venv` and search for the full
`host:port` string instead of the bare number.

## Auth gate pattern for static SPA behind FastAPI

- Splash login card lives directly in `web/dist/index.html` (survives React
  load), fixed + z-index:9999, NEVER removed while unauthenticated — it covers
  all client-side routes. Watch `hashchange`/`popstate` + 2s interval to re-lock.
- Backend: `/api/v1/auth/login` POST {api_key, pin}, constant-time compare
  (`hmac.compare_digest`) for BOTH values, ~0.4s delay on miss vs brute force,
  per-route auth (not global) so login itself is reachable.
- Credentials stored client-side in sessionStorage only.
- RU/EN locales: each locale owns its own splash bg image + text map;
  switcher pills persist choice in sessionStorage.

## Runtime-toggle write/read gap (FastAPI + engine apps)

Classic split-brain: an API endpoint persists a setting to
`config.local.yaml`, but `load_config()` only reads `config.yaml` — and the
running engine only applies enabled-strategy lists at startup. Verify BOTH
directions before claiming end-to-end: (1) loader merges the override file,
(2) engine consumes the loaded value, (3) test with a tmp dir chdir so real
config files are untouched.

## CLOB /prices-history silent trap (Polymarket)

`GET clob.polymarket.com/prices-history?market=<conditionId>` returns **200
with empty `history: []`** — the endpoint requires a numeric **clobTokenId**,
not a conditionId. Symptom: backtest/scanner runs fine but produces zero
data points with no error anywhere. Fix: resolve conditionId → token ids via
Gamma (`clobTokenIds` field on market, JSON-encoded list) and pass
`ids[0]` (YES token). Accept both inputs (isdigit() pass-through).

## Backtest engine honest-baseline pattern

- Costs must be baked into PnL: slippage per side + platform fee on wins;
  entry can't exceed 1.0, exit can't go below 0.0.
- A trade where price moved up can still be net-negative after costs —
  `won` (direction) and `pnl > 0` (profitability) are different booleans.
- Test the math pure (no network) — edge cases like slippage caps are real
  bug catchers (one caught a volatility-sizing floor violation pre-commit).
