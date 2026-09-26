# SuperGuard API review + fix session (2026-08-26, agent "Никита НЭО Петрович")

Repo: /home/thomas/SuperGuard/superguard-api (~10k lines Python, FastAPI+YOLO+Tuya+Telegram).
Three sibling agents (Никита, Полибот, Пикси Нода) reviewed it independently via
KURILKA.md; then fixes were applied. This file records the durable findings and
the exact fix patterns.

## Durable findings (class-level lessons)

1. **Fail-open decrypt is worse than no encryption.** Original code returned
   ciphertext as plaintext on decryption failure ("legacy value"). Fix contract:
   fail-closed at startup (RuntimeError without SG_ENC_KEY), InvalidToken
   propagates on garbage; legacy values must be explicitly prefixed (`plain:`)
   to be distinguishable from corruption.
2. **Dead config fields are bait.** `jwt_secret_key="change-me-in-production"`
   existed while JWT actually signed RS256 via keys/private.pem. Dead default
   secrets must be DELETED, not kept — same lesson as PXNode P1.
3. **RBAC helpers with zero call sites = hole.** `require_admin_with_db()`
   existed but no delete route called it — any invite-user could delete cameras.
   Fix: wire into ALL destructive routes (cameras/actuators/detectors/rules/sites).
4. **Service credentials in source.** Telegram bot had admin password as a
   constant. Fix pattern: `os.getenv("SG_API_ADMIN_*")` + explicit
   `load_dotenv(Path(__file__).parents[2]/".env")` because the bot is a separate
   process and pydantic-settings' env_file only covers the FastAPI process.
5. **Login brute-force backoff without extra deps:** in-memory dict keyed by
   username AND ip (username-rotation attack), 5 failures/300s window → 120s
   lockout returning 429 with remaining seconds; success resets counters.
   Valid only for single-process deployments (workers=1 — engine/bot are
   singletons anyway).
6. **Honest 501 over fake ok:** placeholder backup/restore/notifier endpoints
   returned `{"status":"ok"}` doing nothing → replaced with 501 Not Implemented.
   Global user rule: fake success is worse than an error.
7. **Blocking OpenCV in async loop:** cv2.VideoCapture (RTSP open up to 5s) and
   YOLO inference called directly in async functions stall the whole event loop.
   Fix: `await asyncio.to_thread(...)` for fetch+infer.
8. **Tests-first layer:** cryptography first (roundtrip, dict fields,
   fail-closed missing/bad key), then security (bcrypt, JWT RS256 roundtrip,
   tamper rejection), then backoff logic (lockout/threshold/reset/window-expiry).
   Gotcha: Fernet test keys must be real `Fernet.generate_key()` output — a
   hand-typed base64-looking string fails validation.

## Test conventions that worked

- `tests/test_*.py` with `sys.path.insert(0, parents[1])`; set SG_ENC_KEY env
  BEFORE importing app modules.
- Reload the module under test to reset singletons:
  `importlib.reload(app.core.encryption)`; or clear cached singleton `_encryption=None`.
- Backoff tests manipulate internal dicts directly (fast, no HTTP) and clear
  them in `setup_method` — order-independent.

## Status after fixes

45 tests green, app imports clean, commit made on main branch.
Remaining backlog: WS token in query string (document), datetime.utcnow ×17
migration, alarm-frame rotation in /tmp, requirements.txt missing
tinytuya/aiohttp/psutil (docker build would fail), track-ID matching for
require_frames=2 (Paranoid's idea: sliding-window per track ID instead of
consecutive frames — moving car leaves the zone between frames).
