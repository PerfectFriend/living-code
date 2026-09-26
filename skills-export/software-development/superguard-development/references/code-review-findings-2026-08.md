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

## Open threads (as of 2026-08-26)

- Track-ID matching for moving objects: model.track(persist=True) gives
  stable IDs but they're discarded; strict consecutive_frames=2 breaks
  when car leaves the zone cell between frames. Plan: sliding-window
  "seen N of last M frames" match on track-ID instead of strict streak.
- require_admin_with_db() exists in auth.py with ZERO call sites —
  either finish RBAC enforcement or delete; owner to decide.
- No cooldown after alarm auto-resolve → flicker at threshold can spam
  Telegram re-triggers. Add cooldown tied to track-ID work.
- No git repo for superguard-api (!) — version control needed.
- tests/ empty; priority targets: detection pipeline filter math
  (class/color/zone), actuator set_state, auth flow.
