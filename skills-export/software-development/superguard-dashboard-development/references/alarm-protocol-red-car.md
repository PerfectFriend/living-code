# SuperGuard Alarm Protocol: Red Car Detection & Full Processing

## Overview
Complete alarm protocol for detecting specific target objects (e.g., "red car zone 5") with YOLO + color filter + zone filter, triggering alarms, controlling actuators, and auto-resolving.

---

## 1. Camera Configuration

### Target Format
```
target: "red car zone 5"          # English
target: "красный машина зона 5"   # Russian (masculine)
target: "красная машина зона 5"   # Russian (feminine)
target: "car red zone 5"          # Word order flexible
```

### Zone Format
```json
{
  "zone": [3, 4, 5]    // rows=3, cols=4, target_cell=5
}
```

**Grid numbering (3 rows × 4 cols = 12 cells):**
```
Row 0:  1  2  3  4
Row 1:  5  6  7  8   ← zone 5 = left-middle (x:0-320, y:240-480 on 1280×720)
Row 2:  9 10 11 12
```

---

## 2. Target Parsing (Auto-English + Russian)

**File**: `superguard-api/app/services/detection_engine.py` → `parse_target_text()` + `COLOR_MAP` + `CLASS_MAP`

### Extended CLASS_MAP (Russian)
```python
'car': 2, 'машина': 2, 'авто': 2,
'motorcycle': 3, 'мотоцикл': 3, 'байк': 3,
'bus': 5, 'автобус': 5,
'truck': 7, 'грузовик': 7, 'фура': 7,
```

### Extended COLOR_MAP (All Russian Genders)
```python
'red': [...], 'красный': [...], 'красная': [...], 'красное': [...],
'yellow': [...], 'жёлтый': [...], 'жёлтая': [...],
'green': [...], 'зелёный': [...], 'зелёная': [...],
'blue': [...], 'синий': [...], 'синяя': [...],
'white': [...], 'белый': [...], 'белая': [...],
'black': [...], 'чёрный': [...], 'чёрная': [...],
```

**Red HSV Ranges** (handles hue wrap-around):
- Range 1: `[0, 100, 100]` → `[10, 255, 255]`
- Range 2: `[170, 100, 100]` → `[180, 255, 255]`

---

## 3. Detection Pipeline Flow

```
Frame → YOLO (conf=0.25) → Class Filter (car=2) → Zone Filter (cell 5) → Color Filter (red HSV, min 0.15) → Match
```

### Key Classes
```python
YOLODetector(model_path='yolo11n.pt', conf=0.25, imgsz=640)
ColorFilter(color_ranges=[{'lower': [...], 'upper': [...]}])
ZoneFilter(rows=3, cols=4, cell=5)  # cell=5 = left-middle
Target(classes=[2], color_ranges=[...], description="red car zone 5")
DetectionPipeline(detector, color_filter, zone_filter, target, min_color_fraction=0.15)
```

### Match Criteria
- **Class**: Must be in `target.classes` (e.g., `[2]` for car)
- **Zone**: BBox center must fall in target cell (5)
- **Color**: HSV match fraction ≥ `min_color_fraction` (0.15)

---

## 4. Alarm Trigger Logic

**File**: `DetectionEngine._process_camera()` in `detection_engine.py`

```python
# Consecutive match tracking
if has_matches:
    state.consecutive_matches += 1
    state.consecutive_clean = 0
    
    if state.consecutive_matches >= self.require_frames and not state.alarm_active:
        await self._trigger_alarm(...)  # require_frames=2 default
else:
    state.consecutive_matches = 0
    state.consecutive_clean += 1
    
    if state.alarm_active and state.consecutive_clean >= self.auto_resolve_frames:
        await self._resolve_alarm(...)  # auto_resolve_frames=10 default
```

---

## 5. Alarm Actions (on Trigger)

### 5.1 Create Alarm Record
```python
alarm = Alarm(
    camera_id=camera.id,
    site_id=camera.site_id,
    detector_id=state.detector_id,
    state=AlarmState.triggered,
    confidence=match_conf,
    detection_class="car",
    color_fraction=color_frac,
    alarm_metadata={
        "matches": len(processed.matches),
        "zone": str(state.zone),
        "target": state.target.description,
        "match_details": [...]
    }
)
```

### 5.2 Actuator Control (WS Broadcast)
```python
# DetectionEngine._control_actuators() → WS "actuator.command"
await self.ws_manager.broadcast(str(actuator.site_id), {
    "type": "actuator.command",
    "payload": {
        "actuator_id": actuator.id,
        "action": "on"  # or "off"
    }
})
```

### 5.3 Telegram Notification
```python
# DetectionEngine._send_telegram_alarm()
# Sends annotated frame + inline keyboard:
# [✅ Acknowledge] [🔕 Silence] [📷 Camera View]
```

---

## 6. Actuator Engine Execution

**File**: `superguard-api/app/services/actuator_engine.py`

### Command Queue Processing
```python
async def queue_command(self, actuator_id: str, action: str, alarm_id: str):
    await self._command_queue.put({
        "actuator_id": actuator_id,
        "action": action,  # "on" or "off"
        "alarm_id": alarm_id
    })

# Worker processes with 3 retries + IP rediscovery for Tuya
```

### Supported Actuator Types
| Type | Library/Protocol | Key Method |
|------|-----------------|------------|
| Tuya | `tinytuya` (local LAN) | `device.set_status(True, switch=1)` |
| Sonoff | eWeLink API / LAN DIY | HTTP POST to `zeroconf/switch` |
| Shelly | HTTP RPC | `rpc/Switch.Set` |
| Tasmota | HTTP | `/cm?cmnd=Power%20On` |
| MQTT | `paho-mqtt` | `publish(topic, "ON", qos=1)` |
| HTTP | `aiohttp` | POST to `http_on_url`/`http_off_url` |
| GPIO | sysfs | Write to `/sys/class/gpio/gpio{pin}/value` |

---

## 7. Alarm Resolution

### Auto-Resolve
```python
# After auto_resolve_frames (10) clean frames:
await self._resolve_alarm(db, camera, state)
# → Sets alarm.state = resolved
# → Turns OFF bound actuators
# → WS "alarm.resolved"
```

### Manual Actions (API + Telegram)
| Action | Endpoint / Callback | Effect |
|--------|---------------------|--------|
| Acknowledge | `POST /alarms/{id}/ack` | state=acknowledged |
| Silence | `POST /alarms/{id}/silence` | state=silenced |
| Resolve | Auto after clean frames | state=resolved, actuators OFF |

---

## 8. Configuration Parameters (settings.py)

```python
detection_detect_every: float = 0.5      # YOLO inference interval
detection_update_every: float = 2.0      # Frame fetch interval  
detection_min_conf: float = 0.35         # YOLO confidence threshold
detection_yellow_min_fraction: float = 0.15  # Color filter min
detection_auto_resolve_frames: int = 10  # Clean frames to auto-resolve
detection_require_frames: int = 2        # Consecutive matches to trigger
```

---

## 9. Verification Test Script

**Location**: `/home/thomas/SuperGuard/test_alarm_protocol.py`

```bash
cd /home/thomas/SuperGuard/superguard-api
python3 ../test_alarm_protocol.py
```

### Tests Validated
- ✅ Target parsing (English + Russian, all genders)
- ✅ Zone filter (3×4 grid, cell 5 = left-middle)
- ✅ Color filter (red=1.0, blue=0.0)
- ✅ Pipeline filters (ColorFilter + ZoneFilter)
- ⚠️ YOLO on synthetic frames: NOT tested (needs real camera)

---

## 10. Common Pitfalls & Fixes

| Issue | Root Cause | Fix |
|-------|------------|-----|
| "красная машина" no color ranges | COLOR_MAP missing feminine forms | Added 'красная', 'красное', 'жёлтая', etc. |
| Zone 5 = center? | Grid numbering misunderstanding | Cell 5 = row 1, col 0 (left-middle), NOT center |
| Browser autofill yellow bg | Browser ignores `background: transparent` | Add `WebkitTextFillColor` + `backgroundColor: 'transparent !important'` |
| Rounded inputs visible | `rounded-xl` on Input component | Use native `<input>` with `borderRadius: '0'` |
| Login fails with admin/BabaYaga#878 | API sends `email` but backend expects `username` | Fixed `api.login(username, password)` |
| Dashboard shows old build | Stale npx serve process | Always `pkill -f "npx serve"` before restart |

---

## 11. Deployment Cycle (Local Dev)

```bash
# Frontend (dashboard)
cd /home/thomas/SuperGuard/superguard-dashboard
npm run build
pkill -f "npx serve"
npx serve -s dist -l 3000 &

# Backend (API)
cd /home/thomas/SuperGuard/superguard-api
pkill -f "uvicorn app.main"
uvicorn app.main:app --host 0.0.0.0 --port 3001 &

# Verify
curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/
curl -s http://localhost:3001/api/v1/auth/login -X POST -H "Content-Type: application/json" -d '{"username":"admin","password":"BabaYaga#878"}'
```