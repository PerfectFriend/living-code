# Local fullstack dev pitfalls (GodModePolyBot session 2026-08-25)

Verified fixes from running a FastAPI + React dashboard + Telegram bot locally (no Docker):

## Process-wide HTTP_PROXY leak (root cause of "Server disconnected")
A trading-core module does `os.environ.setdefault("HTTP_PROXY", "socks5h://...")`
at import time. Every httpx/aiohttp client in that process then routes ALL
requests through the SOCKS chain — including calls to localhost.
- Local API clients: `httpx.AsyncClient(trust_env=False)`.
- python-telegram-bot: set `NO_PROXY=api.telegram.org,localhost,127.0.0.1`
  before building the Application.
- Long-polling bots: wrap `run_polling` in a restart-on-crash loop (sleep 10s
  on exception) so transient network errors don't kill the process silently.
Diagnose first by checking server logs: if requests never reach uvicorn,
the client is being proxied away.

## Port choice: avoid browser-blocked ports
Chrome blocks "unsafe" ports (6666 among them, IRC heritage) → ERR_UNSAFE_PORT
with no clear error in the app. Scan free ports with `/dev/tcp` probes and pick
a neutral one (3888 worked; 3000/3001/8000 were taken). Grep-replace across:
.env, CLI defaults, server defaults, frontend config, docs, AND the built
bundle in web/dist/assets/*.js (built HTML references assets with absolute
paths).

## FastAPI static SPA mounting
Mounting StaticFiles only under `/app` breaks SPAs whose built index.html
references `/assets/...` absolutely → user sees bare `{"detail":"Not Found"}`.
Fix: mount the dist dir BOTH at the sub-path and at `/` (html=True).
Auth gate pattern that works without touching the bundle: keep a splash/login
overlay in index.html at z-index 9999, position fixed; it covers all client
routes until key+PIN verify via a POST /api/v1/auth/login endpoint
(constant-time compare both secrets + small delay on failure). Watch
hashchange/popstate + a 2s interval to re-lock if sessionStorage is wiped.

## Env loading gotchas
`uv run` does NOT load .env nor inherit inline VAR=val in background processes;
launch servers as `.venv/bin/python -m uvicorn ...` with explicit env sourcing.
