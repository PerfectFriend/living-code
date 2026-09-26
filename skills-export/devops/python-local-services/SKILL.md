---
name: python-local-services
description: Use when running local Python services (FastAPI/bots).
version: 1.0.0
author: ox-alpha
license: MIT
metadata:
  hermes:
    tags: [fastapi, uvicorn, telegram-bot, proxy, dashboard]
    related_skills: [superguard-api-development, dashboard-fullstack-development]
---

# Local Python Services: operations playbook

## When to Use

Load this skill when running, debugging, or evolving local Python web
services: FastAPI/uvicorn APIs, Telegram bots polling in-process, static
dashboards served by the API — especially when any dependency exports
HTTP_PROXY globally or when ports/configs need migrating.

Hard-won patterns from running FastAPI API + Telegram bot + React dashboard in
one process tree on a machine with a global SOCKS proxy chain.

## 1. Proxy-env leakage (the #1 recurring bug)

Exchange SDKs often do `os.environ.setdefault("HTTP_PROXY", ...)` at import
time — this poisons EVERY httpx/aiohttp client created later in the process,
including ones talking to localhost. Symptoms: "Server disconnected without
sending a response", requests that never appear in server logs.

Fixes (apply all):
- Client to LOCAL API: `httpx.AsyncClient(..., trust_env=False)`.
- python-telegram-bot: set `NO_PROXY=api.telegram.org,localhost,127.0.0.1`
  before starting; Telegram API must go DIRECT, not through Tor/SOCKS chains.
- One retry on stale keep-alive (`RemoteProtocolError`) helps but is NOT the
  root fix — diagnose by checking whether the request reached the server log.
- Long-term: split processes (systemd units with separate Environment), so
  proxy-exporting code and clean clients never share env.

## 2. Port selection and migration

- Some ports (6666 etc.) are browser-blocked; dashboards fail confusingly.
  Scan free ports with `ss -tlnp` + `/dev/tcp` probes before picking; avoid
  typically-occupied 3000/3001/8000/8080.
- When migrating: grep the WHOLE repo including built assets
  (`web/dist/*.js`, docs, .env) — bundles hardcode absolute URLs. Exclude
  `.venv`/node_modules or greps drown in false positives (e.g. `0.666…`).
- Clients read config at STARTUP: after changing .env, restart every consumer
  process or they keep the old address in memory.

## 3. Bot/process resilience

- Wrap `run_polling()` in a restart-on-crash loop (10s backoff) — transient
  network errors raise unhandled exceptions and kill long-lived bots silently.
- Background shells don't inherit inline VAR=val; `set -a; source .env; set +a`
  or load_dotenv() in code.
- Verify server liveness with `ss -tlnp | grep :PORT` before blaming the client.

## 4. Dashboard auth gate (splash pattern)

- Serve the SPA at BOTH `/` and `/app`: built index.html references assets via
  absolute paths (/assets/...) so mounting only under /app yields "Not Found".
- Hard gate = splash div stays in DOM, position:fixed + high z-index covering
  all client routes; listen to hashchange/popstate + a 2s interval re-check so
  clearing sessionStorage slams the gate back down. Never `splash.remove()`.
- Auth = POST /auth/login checking API key + PIN server-side with
  hmac.compare_digest + small delay (anti-bruteforce); PIN lives in .env.
- i18n: data-i18n attributes + dict keyed by locale, per-locale background
  image, language pills persisted in sessionStorage, default from
  navigator.language.

## References

- references/polybot-session-2026-08-25.md — concrete transcript of these bugs
  and fixes in GodModePolyBot (ports, NO_PROXY, crash-loop, splash auth).
