# Detection Engine Patterns — Reference Guide

This file captures the full pipeline code walkthrough, edge cases, and the robust match extraction pattern used in the SuperGuard YOLO detection + alarm system.

## Pipeline Overview

The detection pipeline in `detection_engine.py` processes frames from enabled cameras, runs YOLO object detection, filters by zone (3x3 grid, center cell 5), and triggers alarms with full metadata.

### Key Functions

#### `process(frame: np.ndarray) -> ProcessedFrame`

Runs the full detection pipeline:

1. **YOLO detection** — `self.detector.detect(frame)` returns raw boxes
2. **Class filter** — skip detections not in `self.target.classes` (COCO IDs: 0=person, 1=bicycle, 2=car, 3=motorcycle, 5=bus, 6=train, 7=truck)
3. **Zone filter** — `self.zone_filter.check(frame.shape, det['bbox'])` — only objects in center third (cell 5 of 3x3 grid) pass
4. **Color filter** — `self.color_filter.filter(frame, det['bbox'])` computes color fraction (red fraction in ROI)
5. **Append** — `filtered.append({**det, 'color_fraction': color_frac})`
6. **Annotated frame** — draw green boxes on `frame.copy()` for all filtered detections

**Critical**: The zone filter uses `ZoneFilter(rows, cols, cell)` = `ZoneFilter(3, 3, 5)` — cell 5 is the center of a 3x3 grid. Only objects whose bounding box center falls in cell 5 trigger further processing.

#### `_trigger_alarm(db, camera, state, processed) -> Alarm`

Creates an alarm record from detection results. **This is the most critical function** — it must handle malformed or empty `processed.matches` gracefully.

```python
async def _trigger_alarm(self, db, camera: Camera, state: CameraDetectionState, processed: ProcessedFrame):
    state.alarm_active = True
    
    # ============================================================
    # ROBUST MATCH EXTRACTION — handles empty/malformed matches
    # ============================================================
    match_details = []
    for m in processed.matches:
        cm = m if isinstance(m, dict) else {}  # Guard against non-dict items
        match_details.append({
            "class_name": cm.get('class_name', 'unknown'),   # Default if missing
            "conf": float(cm.get('conf', 0.0)),              # Default 0.0 if missing
            "color_fraction": float(cm.get('color_fraction', 0.0)),  # Default 0.0 if missing
            "bbox": cm.get('bbox', [0, 0, 0, 0])            # Default [0,0,0,0] if missing
        })
    
    # Primary match (first) for alarm fields
    primary_match = match_details[0] if match_details else None
    confidence = primary_match['conf'] if primary_match else None
    detection_class = primary_match['class_name'] if primary_match else None
    color_fraction = primary_match['color_fraction'] if primary_match else None
    
    # ============================================================
    # ALARM RECORD CREATION
    # ============================================================
    alarm = Alarm(
        camera_id=camera.id,
        site_id=camera.site_id,
        detector_id=state.detector_id,
        state=AlarmState.triggered,
        confidence=confidence,              # float or None
        detection_class=detection_class,    # str or None
        color_fraction=color_fraction,      # float 0.0-1.0 or None
        alarm_metadata={
            "matches": len(processed.matches),
            "zone": str(state.zone) if state.zone else "full",
            "target": state.target.description if state.target else "default",
            "match_details": match_details     # ARRAY — critical for Telegram display
        }
    )
    db.add(alarm)
    await db.flush()
```

**Why this matters**: Without the `isinstance(m, dict)` guard and `.get()` defaults, a single malformed match dict would crash the entire alarm pipeline, leaving `confidence`, `detection_class`, and `color_fraction` as `None` in the database.

#### `_send_telegram_alarm(camera, frame, alarm_id, match_details)`

Sends the alarm photo to Telegram with an inline keyboard:

```python
keyboard = [
    [InlineKeyboardButton("✅ Acknowledge", callback_data=f"alarm:ack:{alarm_id}")],
    [InlineKeyboardButton("🔕 Silence", callback_data=f"alarm:silence:{alarm_id}")],
    [InlineKeyboardButton("📷 Camera View", callback_data=f"camera:view:{camera.id}")]
]

# Build caption with match details
caption = f"🚨 ALARM TRIGGERED\n\n"
caption += f"📷 Camera: {camera.name}\n"
caption += f"🕐 Time: {datetime.utcnow().strftime('%H:%M:%S')}\n\n"

if match_details:
    caption += "<b>Detections:</b>\n"
    for i, m in enumerate(match_details[:3], 1):  # Top 3 matches
        caption += f"  {i}. {m['class_name']} ({m['conf']:.2f}) - color: {m['color_fraction']:.2f}\n"

caption += f"\n🆔 <code>{alarm_id}</code>"

# Send photo
import io
ok, buf = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
if ok:
    photo_bytes = io.BytesIO(buf.tobytes())
    photo_bytes.seek(0)
    
    await bot.application.bot.send_photo(
        chat_id=bot.chat_id,
        photo=photo_bytes,
        caption=caption,
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
```

**Critical requirements**:
- `frame` must be a valid `np.ndarray` with shape `(H, W, 3)` in BGR format (OpenCV default)
- `match_details` must be a list of dicts with keys: `class_name`, `conf`, `color_fraction`, `bbox`
- Bot token must be valid — test with `@BotFather` → `/getMe`
- `ParseMode.HTML` must be imported from `telegram.constants`

### Color Fraction Computation (per-match ROI)

```python
# Inside the detection loop, for each detected box:
roi = frame[int(cy1):int(cy2), int(cx1):int(cx2)]  # Crop to bbox
if roi.size > 0:
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    # Red has TWO ranges in HSV (wraps at 0/180)
    red1 = cv2.countNonZero(cv2.inRange(hsv, np.array([0, 100, 100]), np.array([10, 255, 255])))
    red2 = cv2.countNonZero(cv2.inRange(hsv, np.array([170, 100, 100]), np.array([180, 255, 255])))
    red_total = red1 + red2
    total = roi.shape[0] * roi.shape[1]
    color_frac = red_total / total if total > 0 else 0.0  # 0.0–1.0 range
else:
    color_frac = 0.0
```

**Note**: This computes the red color fraction inside the detection bounding box, not the whole frame. This is what gets stored as `color_fraction` in the alarm record and displayed in Telegram alerts.

## Zone Filter (3x3 Grid, Cell 5)

```python
# ZoneFilter is initialized with (rows, cols, cell) = (3, 3, 5)
# Cell numbering: left-to-right, top-to-bottom, 1-9
# Cell 5 = center = row 1, col 1 (0-indexed)

# In the detector, the zone filter checks if the detection bbox center
# falls within the specified cell:

def check(self, frame_shape, det_bbox):
    h, w = frame_shape[:2]
    x1, y1, x2, y2 = det_bbox  # bbox in [x1, y1, x2, y2] format
    center_x = (x1 + x2) / 2
    center_y = (y1 + y2) / 2
    
    cell_w = w / self.rows     # width per cell
    cell_h = h / self.cols     # height per cell
    
    col = int(center_x / cell_w)     # 0-indexed column
    row = int(center_y / cell_h)     # 0-indexed row
    cell_number = row * self.rows + col + 1  # 1-indexed cell number (1-9)
    
    return cell_number == self.cell  # True only for cell 5 (center)
```

**Important**: The bbox coordinates `x1, y1, x2, y2` are in pixel space, originating from the YOLO model output. The center point of the bbox is what gets tested against the grid cells.

## Match Details Schema (per-entry)

Each entry in the `match_details` array has these keys:

| Key | Type | Description |
|-----|------|-------------|
| `class_name` | `str` | Human-readable class name (e.g., "car", "person", "bus") |
| `conf` | `float` | Confidence score from YOLO, 0.0–1.0 |
| `color_fraction` | `float` | Red color fraction in ROI, 0.0–1.0 |
| `bbox` | `[int, int, int, int]` | `[x1, y1, x2, y2]` pixel coordinates in frame space |

**Example entry**:
```json
{
  "class_name": "car",
  "conf": 0.947,
  "color_fraction": 0.852,
  "bbox": [112, 134, 298, 211]
}
```

## Edge Cases & Fixes

| Edge Case | Fix |
|-----------|-----|
| `processed.matches` is empty (`[]`) | `match_details` stays `[]`, `primary_match` is `None`, alarm fields (`confidence`, `detection_class`, `color_fraction`) all become `None`. Alarm still triggers but with null fields — acceptable for "motion detected but nothing recognized". |
| `processed.matches` contains non-dict items | `isinstance(m, dict)` guard skips them; `cm = m if isinstance(m, dict) else {}` ensures `.get()` always works. |
| A match dict is missing `conf` key | `cm.get('conf', 0.0)` defaults to `0.0` instead of crashing with `KeyError`. |
| A match dict is missing `color_fraction` key | `cm.get('color_fraction', 0.0)` defaults to `0.0`. |
| A match dict has `bbox` as wrong type | `cm.get('bbox', [0, 0, 0, 0])` provides safe default. |
| `frame` is `None` when `_send_telegram_alarm` runs | Guard in sender: check `frame is not None` before `cv2.imencode()`. If None, send caption-only message without photo. |
| Bot token becomes invalid mid-session | Periodic health check: `@BotFather` → `/getMe`. If `401`, alert ops and rotate token in `.env`. |
| Zone filter always returns `False` | Verify camera config: `zone: [3, 3, 5]`. If zone is `["full"]` or different `[rows, cols, cell]`, detection won't filter to center cell. |
| Color fraction always `0.0` | Check that YOLO is actually returning detections in the center zone. Verify `color_filter.filter()` is called and its result is used to skip/keep detections. |

## Integration Points

### With `superguard-alarm` Telegram Bot

The `build_alarm_menu()` function in `telegram_bot.py` registers these commands:

| Command | Description |
|---------|-------------|
| `/autoguard` | Toggle AUTO mode (plug OFF auto when target leaves) |
| `/togglealarm` | Manual alarm ON/OFF (photo immediately, no YOLO) |
| `/zone` | Set zone: `N3x4 C9`, `N9 C5`, `off`, `?` |
| `/target` | Set target: `red car`, `white truck`, `person standing`, `?` |
| `/setlocal` | Interface language (RU/EN/ES) — inline buttons |
| `/cam` | Switch/list cameras: `/cam ?`, `/cam status`, `/cam main` |

When an alarm triggers, the bot sends a photo with this inline keyboard:

```python
keyboard = [
    [InlineKeyboardButton("✅ Acknowledge", callback_data=f"alarm:ack:{alarm_id}")],
    [InlineKeyboardButton("🔕 Silence", callback_data=f"alarm:silence:{alarm_id}")],
    [InlineKeyboardButton("📷 Camera View", callback_data=f"camera:view:{camera.id}")]
]
```

Button callbacks route to `handle_callback()` which processes:
- `alarm:ack:{id}` → mark alarm as acknowledged
- `alarm:silence:{id}` → silence/resolve alarm
- `camera:view:{id}` → show camera feed/status

### With `superguard-dashboard` React Frontend

The dashboard displays alarm lists from `GET /sites/{site_id}/alarms`:

- Columns: ID, camera, class, confidence, color_fraction, state, created_at, actions
- Filter by state: triggered, resolved, acknowledged
- Pagination: `skip`, `limit` params
- Click an alarm → expand to show `match_details` array

The frontend reads `alarm_metadata.match_details` from the REST API and renders each match as a row with class name, confidence badge, and color fraction indicator.

### With `superguard-evolution` Evolution Cycles

Each 2-hour evolution cycle includes:
1. **Tests** — verify `detection_engine.py` syntax, test zone filter with sample frames, validate alarm metadata schema
2. **Debug** — check bot running, fallback config, OpenCode keys, USB drive status
3. **USB Backup** — backup `superguard.db` and `detector` configs to USB flash
4. **Telegram Report** — send pulse report to topic via CathedralMaster_bot
5. **Version Badge** — increment evolution cycle (A00, A01, A02, ...)

The evolution oracle may propose mutations to the detection pipeline (e.g., change zone from 3x3 to 5x5, add new target class) and the fitness gate evaluates against the test suite.

## Installation & Reload

After modifying `detection_engine.py`, restart the API service to pick up new config:

```bash
sudo systemctl restart superguard-api
# Or, in foreground:
cd /home/thomas/SuperGuard/superguard-api && source .venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 3001
```

**Note**: The DetectionEngine caches camera configuration on startup. New camera config or detector settings in the DB are only read on service restart. No hot-reload mechanism is currently implemented — document this as a known limitation.

## References Within This Skill Ecosystem

- `superguard-alarm` — Telegram bot menus, actuator control, command handling
- `superguard-evolution` — Evolution cycles, oracle mutations, pulse system
- `superguard-dashboard` — React frontend, alarm list UI, match_details display
- `superguard-development` — Full SuperGuard security platform patterns

---

*Generated during autonomous evolution cycle 22.08.2026. Covers detection_engine.py v0.1.0, Telegram bot integration, and all pitfalls discovered during autonomous operation.*