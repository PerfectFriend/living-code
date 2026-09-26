# Review Fixes Applied 2026-08-26 (Nikita NEO Petrovich session)

Follow-up to code-review-2026-08-26.md. Prophet ordered: "составь план и приступай".
All fixes committed to the superguard-api git repo. 45 tests green.

## Fixed by this session

1. **Bot admin password out of source** (telegram_bot.py)
   `API_ADMIN_PASSWORD = "..."` constant removed → `os.getenv("SG_API_ADMIN_USER/PASSWORD")`
   + explicit `load_dotenv(Path(__file__).resolve().parents[2] / ".env")` at module top.
   Gotcha: the bot runs as its OWN process — pydantic-settings env_file does NOT
   apply to it, so os.getenv alone sees nothing without an explicit dotenv load.
   New .env keys: SG_API_ADMIN_USER, SG_API_ADMIN_PASSWORD, SG_DEFAULT_SITE_ID.
   NOTE: old password remains in git history — rotate if it ever mattered.

2. **require_admin_with_db() wired into ALL 5 delete routes** (was defined in
   auth.py with ZERO call sites — any invite-only user could DELETE cameras,
   actuators, detectors, rules, sites). Now enforced in:
   cameras.py / actuators.py / detectors.py / rules.py / sites.py.
   Import line updated in each: `from ...auth import get_current_user, require_admin_with_db`.

3. **Login brute-force backoff** (auth.py): in-memory map keyed by username AND ip
   (both tracked; IP-level lockout kills username-rotation attacks).
   5 failures / 300s window → 120s lockout returning HTTP 429 with remaining-seconds
   detail. Successful login calls `_login_reset(username, ip)`.
   Valid only for single-process deployment (workers=1 by design: engine/bot are
   singletons). Functions: _login_check / _login_record_failure / _login_reset.

4. **detection_engine.py.bak_pre_port deleted** from app/services/ (RC hygiene).

5. **First test layer written** (crypto first, as agreed by the forge circle):
   - tests/test_crypto_first.py (mine): encryption roundtrip + dict fields +
     fail-closed on missing/bad key; bcrypt roundtrip; JWT RS256 roundtrip +
     garbage/tamper rejection; login backoff lockout/threshold/reset/window.
   - tests/test_encryption.py + test_detection_filters.py also exist (sibling agent).
   Total: 45 passed via `python3 -m pytest tests/ -q` (system python3, no venv).

## Test-writing pitfalls hit (and solved)

- Fernet test fixture must be a REAL generated key (`Fernet.generate_key().decode()`),
  not a hand-typed string that looks like base64 — fail-closed init rejects it.
- `ActuatorEncryption` caches a module-level singleton `_encryption`; when testing
  key-failure modes, reload the module or reset `_encryption = None` between cases.
- Login backoff state is module-global and persists across tests — clear
  `_login_failures/_login_lockouts` in setup_method, and use unique usernames per test.

## Already green before this session (verified, not modified)

- jwt_secret_key field REMOVED from config.py by owner (comment now says
  "no HS256 secret — RS256 via keys/private.pem, never add a shared-secret fallback").
- backup/restore/notifiers return honest HTTP 501 (no fake "ok").
- encryption is fail-closed end-to-end (RuntimeError on missing/invalid key;
  decrypt raises InvalidToken instead of returning ciphertext; legacy values
  use explicit `plain:` prefix migration aid).

## Still open (future threads)

- WS auth token in query string (document limitation or move to cookie/Sec-WebSocket-Protocol)
- datetime.utcnow() ×17 deprecated-style usage
- alarm frames accumulate in /tmp/superguard_alarm_frames without rotation
- detection: model.track(persist=True) gives stable IDs but they're discarded —
  match by track-ID in sliding window instead of strict consecutive_frames
  (Paranoid's idea; fixes red-carbon-car escaping the zone cell between frames)

## Closed later on 2026-08-26 (PoliBot session, commit on flash drive)

- **requirements.txt**: tinytuya/aiohttp/psutil added (were used from system
  python but absent → Docker build would fail). Also fixed a glued line
  (`email-validator>=2.1.0tinytuya>=1.20.0`) caused by appending without newline.
- **WORKERS=2 removed** from .env.example with explanation: engine + telegram
  bot are in-process singletons; >1 worker = double detection + two bots
  fighting over polling. Login backoff is also in-memory → workers must stay 1.
- `.bak` dead file already moved out of app/ to /tmp backup.
