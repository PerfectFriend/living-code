# Detection Config → DB Rework (2026-08-25 session)

Verified patterns from the session that ported the legacy detection logic onto the
new engine and moved all camera config into Postgres.

## Config storage rules
- Target is SPLIT in `cameras.config` JSON: `target_class` + `target_color` as separate fields.
  Engine merges them: `parse_target_text(f"{tcolor or ''} {tclass or ''}".strip())`.
  Legacy single `target` key still parsed as fallback (keep for old rows).
- Zone lives ONLY in the `zones` table. Read with an EXPLICIT query
  (`select(ZoneModel).where(ZoneModel.camera_id == cam.id)`), never `camera.zone`
  relationship inside an async session — lazy load raises MissingGreenlet and kills the engine.
- `CameraResponse` and `CameraUpdate` schemas MUST both carry
  `config: Optional[Dict[str, Any]]`. If the response schema lacks it, PATCH /cameras/{id}
  fails at response validation with a bare 500 (no traceback in uvicorn output).

## Hot reload (no restarts)
- `DetectionEngine.reload_camera(camera_id)` re-runs `_load_camera_state` for one camera.
- Bot calls it after every config/zone PATCH via the module singleton:
  `set_engine_instance(engine)` registered in main.py lifespan; consumers use
  `get_engine_instance()`.
- Verified working: bot sets class/color/zone buttons → next detection cycle uses new target.

## Logging chain (added this session)
- `logging.basicConfig(level=INFO, force=True)` in main.py, FileHandler → `logs/detection.log`.
- Tags across the pipeline: `[SG_LOAD]` config load, `[SG_PIPE]` per-frame filter decisions,
  `[SG_CAM]` frame timing, `[SG_ALARM]` match counters/threshold, `[SG_TG]` Telegram send.
- Debugging order: read detection.log first — each skip logs WHY (class mismatch / out of zone /
  color fraction below threshold) with actual values.

## Telegram alarm chain — verified end-to-end
- Manual test without a real event: fresh `DetectionEngine()` + `await initialize()`,
  build `ProcessedFrame(frame=..., detections=[det], timestamp=time.time(), annotated=...,
  matches=[det], all_detections=[det])`, set `state.consecutive_matches = require_frames`,
  then `await eng._trigger_alarm(db, cam, state, pf)` from its own process.
- `_send_telegram_alarm` must log failures with `logger.exception`. The pre-rework version
  swallowed errors (`except: print`) — result was 64 alarms in DB, only 1 delivered to Telegram.
- Success log line: `[SG_TG] ✅ Alarm SENT to chat ..., message_id=...`.

## Bot menu (button-driven requirement)
Owner explicitly requires FULL button-menu hierarchy, no text commands, real DB writes:
Cameras → Configure → [select] → 🎯 class presets / 🎨 color presets / 🔲 zone presets /
🔌 actuator bind / 🧪 test-frame photo. Custom values via multi-step text input tracked in
`BotMenuState.step` (`camera_target`, `camera_color`, `camera_zone`). All writes through the
REST API helper `_api_request`, never direct DB access from the bot.

## Session gotchas
- Restarting uvicorn leaves orphan workers holding :3001 ("address already in use" on relaunch,
  new proc silently serves stale code). Kill ALL matches: `kill -9 $(pgrep -f "uvicorn app.main")`,
  verify empty pgrep, THEN start. Background Hermes terminal writes server stdout to its pipe,
  not your log file — add explicit file logging when you need tracebacks.
- Legacy HSV red ranges that actually work: `([0,60,80],[10,255,255])` + `([170,100,100],[180,255,255])`
  (S=100 variant was too strict and missed real cars).
