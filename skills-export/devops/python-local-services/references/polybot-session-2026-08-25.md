# GodModePolyBot session transcript (2026-08-25) — concrete bug/fix log

Session where every pattern in SKILL.md §1–4 was discovered and verified.

## Bug 1: "Server disconnected without sending a response" (bot → local API)

- Root cause chain: `src/clients/clob.py` exports
  `HTTP_PROXY=socks5h://127.0.0.1:10815` process-wide at import; the Telegram
  bot's httpx client inherited it and sent `http://127.0.0.1:PORT` through the
  Tor chain.
- First fix attempt (retry on RemoteProtocolError + timeout 10→30s) treated the
  symptom only — requests still died twice against the same wall.
- Real fix: `trust_env=False` on the bot's API client.

## Bug 2: bot dies silently with telegram.error.TimedOut

- Same root cause, other direction: python-telegram-bot sent api.telegram.org
  traffic through the SOCKS chain; a chain hiccup raised unhandled TimedOut
  and killed polling.
- Fix: set NO_PROXY for api.telegram.org/localhost before run_polling, plus
  wrap polling in `while True: try run_polling except: sleep(10)` crash-loop.

## Port migration 6666 → 3888

- 6666 is browser-blocked (unsafe-port list). Scanned candidates via
  `/dev/tcp/127.0.0.1/PORT` probes; 3888 free and safe.
- Replaced in: .env, cli defaults, server.run_api, handler texts,
  EVOLUTION-PLAN md, web/src/config.ts, AND the built bundle
  web/dist/assets/index-*.js (+ .map). Greps must exclude .venv — pandas/numpy
  tests contain thousands of `0.666…` false positives.
- Consumers cache config at startup: the running bot kept dialing :6666 until
  restarted even after .env changed.

## Dashboard "Not Found" at /

- SPA was mounted only under /app while built index.html loads /assets/*
  absolutely → bare JSON {"detail":"Not Found"} at /.
- Fix: mount StaticFiles(html=True) at both /app and /.

## Splash auth gate (final working pattern)

- index.html: #splash fixed inset-0 z-9999 with bg image + glass card;
  enter() hides it (display:none), lock() re-shows and clears fields.
- Route watchers: hashchange/popstate handlers + setInterval(2s) checking
  sessionStorage keys; gate re-slams if session wiped mid-session.
- Backend: POST /api/v1/auth/login {api_key,pin} → hmac.compare_digest both
  vs .env GODMODE_API_KEY/GODMODE_PIN + asyncio.sleep(0.4) on mismatch.
- i18n RU/EN: data-i18n attrs, per-locale bg (splash-bg.jpg /
  splash-bg-alt.jpg), pills top-right, sessionStorage 'gmp_lang', default from
  navigator.language.

## Test suite

41 tests green after each change (`uv run pytest -q`); commits pushed to USB
git remote after each logical unit.
