# SuperGuard Code-Review Findings (2026-08-26 multi-agent audit)

Condensed from a 3-agent parallel review of superguard-api (~10.7k lines).
Use this as a checklist when touching the codebase again.

## Fixed / verified patterns

### SG_ENC_KEY fail-closed (app/core/encryption.py)
- NEVER generate Fernet key at runtime when SG_ENC_KEY missing. A
  runtime-generated key is lost on restart → all encrypted actuator
  credentials (Tuya local_key) become garbage.
- Correct behavior: raise RuntimeError at startup with instructions:
  `python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
  then put key into .env as SG_ENC_KEY.
- NEVER print the key value to stdout/logs — compromise of every stored credential.
- Smoke test: encrypt/decrypt roundtrip + empty-key-must-raise check.

### JWT: RS256 only, no HS256 fallback
- jwt_secret_key field was REMOVED entirely from config (was
  "change-me-in-production"). JWT signed RS256 via keys/private.pem
  (git-ignored). Comment in config.py: "Never add a shared-secret
  fallback here."
- Same disease appeared in PXNode config.go ("change-me-in-production"
  default without validation) — this default-secret pattern recurs;
  grep for it on any audit.

### Blocking OpenCV inside async event loop
- cv2.VideoCapture open (RTSP up to 5s) + cap.read() + YOLO inference
  are ALL blocking. Called directly in async functions they freeze the
  whole event loop: bot, API, WebSocket stall each cycle per camera.
- Fix applied: `await asyncio.to_thread(self._fetch_camera_frame_sync, camera)`
  and `processed = await asyncio.to_thread(state.pipeline.process, frame)`
  (detection_engine.py ~lines 801/883).

### Honest 501 instead of fake success stubs
- Global rule (owner): NO imitation functionality. Endpoints that don't
  work must return HTTP 501 Not Implemented with explanation, never
  {"status": "ok", "...(placeholder)"}. Applies to backup/restore,
  notifier tests (email/pushover/webhook/mqtt/signal), anything fake-ok.
- Telegram notifier IS real; other channels 501 until implemented.

## Hygiene rules

- requirements.txt MUST include everything imported by app/ (tinytuya,
  aiohttp, psutil were missing — Docker build would fail). Also watch
  for concatenated lines in requirements.txt (email-validator line was
  glued to tinytuya line).
- No *.bak* / *.orig files inside app/ — move dead weight to /tmp backup.
- WORKERS env var removed/commented: detection engine and telegram bot
  are in-process singletons; uvicorn --workers 2 would double-detect and
  fight over bot polling. Never re-add multi-worker support casually.
- print() vs logger: use logger everywhere (SG_* tags convention:
  [SG_LOAD]/[SG_PIPE]/[SG_CAM]/[SG_ALARM]/[SG_TG]).
- datetime.utcnow() deprecated in 3.12 — migrate eventually (~17 call sites).

## Open threads (status updated after the follow-up audit)

- Track-ID matching for moving objects: model.track(persist=True) gives
  stable IDs but they're discarded; strict consecutive_frames=2 breaks
  when car leaves the zone cell between frames. Plan: sliding-window
  "seen N of last M frames" match on track-ID instead of strict streak.
- **RESOLVED** — require_admin_with_db() had zero call sites: RBAC is now
  enforced via `require_capability(...)` in 8 endpoints (alarms, actuators,
  cameras, false_alarms, sites) plus role checks in the handover service.
  Still asymmetric in places — `create_binding` lacks the admin guard its
  `delete_binding` sibling has; check per-verb symmetry, not per-file.
- **RESOLVED** — tests/ empty: 624 tests across 51 files, including a
  dashboard-contract test that reads the real UI source and an e2e alarm
  rule test driving the real DetectionEngine.
- **RESOLVED** — no git repo: the project is under version control.
- No cooldown after alarm auto-resolve → flicker at threshold can spam
  Telegram re-triggers. Add cooldown tied to track-ID work.

## New open threads from the follow-up audit

- **Alarm routes are unauthenticated** (`app/api/v1/endpoints/detection.py`):
  `/trigger`, `/cancel`, `/state` carry no auth dependency. Add
  `get_current_user` + a capability check, and a test that asserts 401/403
  without a token.
- **`detector_health` service is dead and broken**: it assigns columns the
  `Detector` model does not map (migration `added1a2b3c4d` adds them, the
  ORM does not know them). Assignment silently does nothing; reading raises
  `AttributeError`. Either map the columns on the model or delete the
  service — do not leave both halves.
- **The alarm path never reaches DB notifiers**: `notify.send_to_all` is
  called only by the camera/actuator health monitors. The alarm path sends
  Telegram only, so email/webhook/sms/pushover/mqtt/signal are unreachable
  from the product's main event.
- **`.env` ownership vs the deployed unit**: `deploy/superguard-node.service`
  runs as `superguard` and the preflight refuses to start when the unit's
  user cannot read `superguard-api/.env` (exit 78, restart loop). Keep 0600
  but hand ownership to the service account.
- **Legacy package `superguard/` is dead code**: the new API imports nothing
  from it; `superguard/telegram/telethon_bot.py` has zero importers and
  never worked. Candidate for `archive/` — but check with the owner, it is
  honest code and may be deliberately kept.
- **CI is gated on a deleted directory**: job `desktop` does `cd desktop`
  and the directory no longer exists; `build` depends on it, so images are
  never built.

