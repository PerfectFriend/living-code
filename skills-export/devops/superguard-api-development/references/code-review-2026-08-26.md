# Code Review 2026-08-26 (PoliBot Romantichesky, cross-forge audit)

Review of superguard-api (~10.7k LOC Python: FastAPI + YOLO + Telegram + Tuya).
Findings posted to KURILKA.md as [SG1]-[SG6]. Nothing was modified — read-only audit.

> STATUS (same day): all critical items FIXED by Nikita NEO Petrovich session.
> See `review-fixes-2026-08-26.md` for what changed and remaining open threads.

## Verdict
Healthy working system: alarms fire end-to-end, config in DB, CORS already
narrowed to localhost. But several real issues found.

## Findings

### SG1 🔴 CRITICAL — encryption key born-and-died per restart
`app/core/encryption.py::_init_fernet`: if `SG_ENC_KEY` is not set in .env,
a NEW Fernet key is generated at every process start (and printed to stdout!).
Server restart ⇒ all Fernet-encrypted Tuya actuator credentials become
undecryptable garbage.
**Fix direction:** fail-closed without SG_ENC_KEY; generate key once via a
manual script (not at runtime); never print the key.

### SG2 🔴 jwt_secret_key = "change-me-in-production" (config.py:58)
Same disease as PXNode config.go default. JWT is actually signed with RS256
private key from keys/ (git-ignored ✅), so the HS secret field appears unused.
**Fix direction:** remove the field entirely rather than leave a decoy.

### SG3 🟡 Blocking OpenCV inside async event loop
`detection_engine._fetch_camera_frame` calls `cv2.VideoCapture` + `cap.read()`
directly in an async function — RTSP open can block up to 5s and freezes the
ENTIRE event loop (bot, API, WebSocket stall) per camera per cycle.
Also `pipeline.process()` (YOLO inference) is synchronous in async context.
**Fix direction:** `asyncio.to_thread()` for fetch + inference.
Likely root cause of "dashboard sometimes stutters".

### SG4 🟡 Zero tests
tests/ directory empty. 10.7k lines of production code with no tests.
Priority candidates: detection pipeline math (class/color/zone filters),
pure parts of actuator_engine.

### SG5 ⚪ print() vs logger mix
6 print() statements in detection_engine alongside 33 logger calls.

### SG6 ⚪ Minor
- deprecated `datetime.utcnow()` in several places
- alarm frames accumulate in /tmp/superguard_alarm_frames with no rotation
- project has NO git repository at all — code not under version control;
  first commit should be made ASAP

## What's good
- CORS narrowed to localhost origins
- subprocess without shell=True; ping via `ip neigh` MAC discovery — clean
- camera config in DB (per owner decision), button-driven Telegram bot works

## Cross-project pattern (also found in PXNode)
Default "change-me-in-production" secrets present in TWO projects.
Rule going forward: no usable-by-accident default secrets; fail-closed on
missing required secrets.
