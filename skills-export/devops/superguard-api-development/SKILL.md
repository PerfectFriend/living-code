---
name: superguard-api-development
description: "SuperGuard API: FastAPI, Prometheus, YOLO, Tuya actuators."
trigger: "Use when working on SuperGuard API backend services."
---

# SuperGuard API Development Patterns

## Overview
Reusable patterns for developing the SuperGuard API (FastAPI + SQLAlchemy + Redis + Telegram + YOLO detection).

## Core Patterns\n\n### 1. Prometheus Metrics Integration\nSee `references/prometheus-metrics-pattern.md` for comprehensive metrics setup.\n\n### 2. Actuator Engine with Tuya\n- MAC-based IP discovery via ARP (`/proc/net/arp`)\n- Encrypted credential storage (Fernet)\n- Command queue with Redis pub/sub\n- Health monitor with 60s interval\n- **Real credential discovery** from DB history / `sguard.env.backup`\n- **Tuya v3.4 status verification** via `python /tmp/tuya_verify_real.py`\n\n### 3. Detection Engine\n- YOLOv11 pipeline with color/zone filters\n- Consecutive frame matching for alarm trigger\n- Auto-resolve after N clean frames\n- WebSocket broadcasting for real-time UI\n\n### 4. Telegram Bot with Inline Keyboards\n- Alarm notifications with photo + Acknowledge / Silence / Camera View\n- Callback handlers for alarm state transitions\n\n### 5. Camera Health Monitor\n- RTSP/HLS stream connectivity checks\n- Online/offline status tracking\n\n## Known Issues (code review 2026-08-26)
See `references/code-review-2026-08-26.md` for the full cross-forge audit and
`references/review-fixes-2026-08-26.md` for the fix session (2026-08-26, all
applied + committed, 45 tests green: admin creds → .env with explicit
load_dotenv in bot process; require_admin on all 5 delete routes; login
backoff username+IP 5/300s→120s lockout; first crypto test layer).
Still open: cv2/YOLO to_thread refactor, WS query-token, utcnow() cleanup,
frame rotation, requirements.txt gaps, track-ID matching for require_frames.

## Pitfalls & fixes (2026-08-27 session)
- **Alarms NEVER trigger — missing `self.alert_duration`.** `DetectionEngine`
  referenced `self.alert_duration` inside `_process_camera` (the
  `if elapsed >= self.alert_duration` gate) but `__init__` never set it. At
  runtime this raised `AttributeError` and the detection loop died silently —
  the server stayed "up" (health OK, logs flowing) but no alarm was ever
  raised, so a red car in-zone was never caught. **Fix:** add
  `detection_alert_duration: float = 5.0` to `Settings` in `app/core/config.py`
  and assign `self.alert_duration = settings.detection_alert_duration` in
  `DetectionEngine.__init__`. When touching any `self.<x>` used in the loop,
  grep `__init__` to confirm it is assigned — a missing attribute fails only
  at first match, not at import.
- **Telegram topic 252 lives in the SUPERGROUP, not the private Hermes chat.**
  `TELEGRAM_CHAT_ID` in `superguard-api/.env` is the private user chat
  (`143293811`); topic 252 (the SuperGuard dev-report topic) is inside the
  supergroup `-1004431090317`. Sending to `CHAT_ID` + `message_thread_id=252`
  fails with `Message thread not found`. Use `chat_id=-1004431090317`,
  `message_thread_id=252`. A ready script exists at
  `superguard-api/scripts/send_kurilka.py` (loads `.env` via `python-dotenv`,
  never prints the token). Reuse it instead of hand-rolling bot calls.
- **`sguard.env` token is masked (`***`).** Do not read credentials from
  `sguard.env` expecting a real token; the running process loads the real one
  from `superguard-api/.env` via `python-dotenv`. To send as the bot, load
  `.env` the same way (`from dotenv import load_dotenv;
  load_dotenv(Path(__file__).resolve().parent.parent / ".env")`) and pass
  `os.getenv("TELEGRAM_BOT_TOKEN")` straight into `Bot(token=...)` — never
  echo or print it.
- **Red-car trigger test recipe:** `references/red-car-trigger-test-recipe.md`
  — how to prove alarms actually fire without a live camera.

## Pitfalls & fixes (2026-08-28 session)
- **The API server is owned by systemd, NOT by manual uvicorn.** A manual
  `uvicorn app.main:app --reload --port 8000` (or background terminal launch)
  spawns a SECOND master that races the systemd unit `superguard-api.service`
  `superguard-api.service` for port 8000 (Restart=always), producing 5 zombie masters and a doubled
  detection singleton. **Fix when restarting:** `sudo systemctl restart
  superguard-api.service` — never launch uvicorn by hand in the same session
  that also has the unit running. Kill stray masters with
  `pkill -f "uvicorn app.main:app"` then confirm exactly ONE
  `systemctl is-active superguard-api.service` instance. After any code edit,
  a single `systemctl restart` reloads cleanly.
- **Login 500s: naive vs aware datetime into `TIMESTAMP WITHOUT TIME ZONE`.**
  Code stored `datetime.now(timezone.utc)` (tz-aware) into Postgres columns
  declared `TIMESTAMP WITHOUT TIME ZONE` (naive); asyncpg rejects tz-aware
  writes → `/auth/login` returned 500 and no token was ever issued. **Fix:**
  write naive datetimes (`.replace(tzinfo=None)`) to match the column type — do
  NOT switch the column to `WITH TIME ZONE` unless you also migrate every write
  site. This was the real cause of "login broken", not the auth logic.
- **`/api/system/status` returned 404.** A real aggregated status endpoint did
  not exist (only `/health` → `{"status":"ok"}`). Added
  `GET /api/v1/system/status` (requires auth) aggregating database (asyncpg
  counts), redis (ping + dbsize), docker (`docker inspect` restart policy +
  health), mediamtx URLs. Use it for the watchdog, not `/health`.
- **XTTS voice is ALIVE in CPU mode — do NOT report it dead.** The pipeline
  lives in pinned venv `/home/thomas/.venv-tts11` (python3.11, TTS 0.22.0).
  Master confirmed a real cloned-voice reply in TG topic 252. (A compacted
  session summary once falsely said "XTTS dead, Piper CPU" — that was an agent
  error.) For SuperGuard voice-alarm use the same XTTS v2 + cloned speaker
  reference `/home/thomas/.hermes/voice-memos/hello_voice.ogg`; play MP3/WAV via
  `ffmpeg` (system has ffmpeg, no sounddevice needed in project venv).
- **Tests run inside the project venv, not system python3.** `python3 -m
  pytest` gave 57 passed in `.venv` (`cd superguard-api && .venv/bin/python -m
  pytest -q`). Use the project `.venv`, not bare `python3`, or imports differ.

## Detection tuning lessons
- **Strict consecutive-frame matching loses moving targets.** `require_frames=2`
  with a hard consecutive streak fails whenever the car leaves the zone cell
  between frames (the "one frame out of two" failure). The engine already runs
  `model.track(persist=True)` — track IDs are available but discarded when
  parsing boxes. Proper fix: match by track ID over a sliding window (N hits
  in last M frames anywhere), not by raw frame adjacency.
- **Event-loop freeze:** `_fetch_camera_frame` runs blocking
  `cv2.VideoCapture` (open ≤5s + read ≤10s) directly in async code — the whole
  API stalls each cycle (observed /health timeouts). Wrap in
  `asyncio.to_thread`. Still open as of 2026-08-26.

## Secrets: never trust a response to be safe
`Actuator.config` and `Notifier.config` are Fernet-encrypted at rest, and the
API masks credentials in every response (see
`references/secret-exposure-paths.md`). Two traps when editing these
endpoints: a masked value coming back from the UI must mean "unchanged", not
"set to ********" — otherwise a rename silently destroys the stored Tuya key
or bot token; and `Camera.stream_url` is still returned as stored, embedded
`rtsp://user:pass@` and all. Do not log it, and do not blank it in a response
— that breaks video playback. Playback should move to MediaMTX, which is
already proxied at `/stream/`.

## Project Structure\n```
app/
├── api/v1/endpoints/     # REST endpoints
├── core/                 # Config, database, encryption
├── models/               # SQLAlchemy models
├── services/             # Business logic
│   ├── actuator_engine.py
│   ├── actuator_health.py
│   ├── camera_health.py
│   ├── detection_engine.py
│   ├── metrics.py        # Prometheus metrics
│   ├── redis_manager.py
│   └── telegram_bot.py
└── main.py               # FastAPI factory
```

## Common Commands
```bash
# Run API
cd superguard-api && python -m uvicorn app.main:app --reload --port 8000

# Tests (system python3, no venv needed)
python3 -m pytest tests/ -q

# Bot admin credentials live in .env (SG_API_ADMIN_USER/PASSWORD/SITE_ID),
# NOT in source. The bot process loads .env itself via load_dotenv.

# Login brute-force protection is built into /auth/login:
# 5 failures per (username|ip) within 300s -> HTTP 429 lockout for 120s.

# Test metrics
curl localhost:8000/metrics

# Provision Tuya credentials (real keys from DB history / sguard.env.backup)
python provision_tuya.py --update --actuator <id> --device-id <id> --local-key <key>

# Verify Tuya connection (tinytuya status check)
python /tmp/tuya_verify_real.py

# Check actuator status via API (post-credential-refresh)
# NOTE: read admin credentials from .env (SG_API_ADMIN_USER/SG_API_ADMIN_PASSWORD) —
# never inline them in commands or docs.
SG_USER=$(grep '^SG_API_ADMIN_USER=' .env | cut -d= -f2-)
SG_PASS=$(grep '^SG_API_ADMIN_PASSWORD=' .env | cut -d= -f2-)
curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"$SG_USER\",\"password\":\"$SG_PASS\"}" | python3 -c "
import sys, json; token = json.load(sys.stdin)['access_token']
import urllib.request
req = urllib.request.Request(
  'http://localhost:8000/api/v1/sites/00bab373-4b0b-4a82-899b-316b493f0935/actuators',
  headers={'Authorization': f'Bearer {token}'}
)
print(json.loads(urllib.request.urlopen(req, timeout=10).read()))
"
```