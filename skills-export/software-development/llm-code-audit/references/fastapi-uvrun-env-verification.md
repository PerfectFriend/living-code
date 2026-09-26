# Verifying a FastAPI backend whose data lives behind a proxy chain

## Problem class
You inherited an AI-written FastAPI service. You need to prove the endpoints
return REAL data (not mocks), but the data source sits behind a SOCKS proxy
(e.g. ParanoidX chain at `socks5h://127.0.0.1:10815`) and the service reads
auth/credentials from env / `.env`. Naive `uv run uvicorn ...` + `curl` loops
fail in confusing ways.

## `uv run` env-var isolation (the trap that wastes an hour)
- Inline `VAR=val uv run uvicorn src.api.server:app ...` does NOT reliably
  propagate `VAR` into the uvicorn subprocess. The background-task wrapper also
  strips inline `VAR=val` prefixes.
- `uv run` auto-loads `.env` for `uv run python -c "..."`, BUT a `uvicorn`
  subprocess started under it may still read env at import time and see a
  different value than you expect (e.g. a stale `GODMODE_API_KEY` left in the
  shell `export` overrides `.env`; `uv run` inherits the parent-shell export and
  ignores `.env`).
- Symptom ladder: `503 not configured` → key unset; `401 invalid` → key set but
  value mismatch between server and client.

### Reliable paths (use one)
1. **In-process TestClient** (best for verification, no port, no auth race):
   ```python
   import os
   from dotenv import load_dotenv
   load_dotenv()                       # reads .env into os.environ
   KEY = os.getenv("GODMODE_API_KEY")
   from fastapi.testclient import TestClient
   from src.api.server import app      # import AFTER load_dotenv
   c = TestClient(app)
   r = c.get("/api/v1/markets?limit=3", headers={"X-API-Key": KEY})
   print(r.status_code, r.json())
   ```
   Run with the proxy in the env so the backend's SDK calls go through the chain:
   `HTTP_PROXY="socks5h://127.0.0.1:10815" HTTPS_PROXY="socks5h://127.0.0.1:10815" uv run python verify.py`
2. **Direct venv python** (when you must bind a real port):
   `.venv/bin/python -m uvicorn src.api.server:app --host 127.0.0.1 --port 6666`
   launched with the key in the SAME command — but inline `VAR=val` still gets
   stripped by the background wrapper, so prefer TestClient, or put the key in
   `.env` AND `unset` any conflicting shell export first.

## FastAPI auth header detail
Many hand-rolled FastAPI auth deps read a header named `X-API-Key` (via
`APIKeyHeader(name="X-API-Key")`), NOT a custom/Bearer header. Sending the wrong
header name yields `401 Invalid or missing API key`. Check `security.py` for the
actual `API_KEY_HEADER` constant before debugging the key value.

## What "real, not mock" looks like
- `/api/v1/markets` returns live questions with `volume`/`liquidity` from the
  upstream (Polymarket gamma / Kalshi). Empty or hardcoded lists = mock.
- A live `/status` endpoint should read from the running orchestrator singleton
  (e.g. `get_strategy_orchestrator()`) and report `proxy_alive`, per-strategy
  `last_scan`, `signals_generated`, `dry_run` — not constants.
- Proving dry-run: a generated order must reach the execution engine and return a
  `ParentOrder` WITHOUT a real exchange submit (guard on `is_dry_run`).
