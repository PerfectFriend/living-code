# SuperGuard Alarm Integration — Session 2026-08-22

## Core Functions Working

| Component | Status |
|-----------|--------|
| **Real Tuya actuator control** | ✅ Both plugs (192.168.1.128/.129) respond to on/off via tinytuya 3.4 |
| **DetectionEngine → ActuatorEngine** | ✅ Alarm → actuators ON → auto-resolve → actuators OFF |
| **Telegram inline keyboards** | ✅ ack/silence/camera:view callbacks implemented in `_route_inline_callback()` |
| **Alarm photo** | ✅ Uses YOLO-annotated frame (`processed.annotated`), NOT raw camera |
| **Auto-resolve** | ✅ After 5 clean frames (configurable `auto_resolve_frames`) |
| **WebSocket (Redis pub/sub)** | ✅ Replaces polling for real-time dashboard updates |

## Test Result (Verified)
```
BEFORE trigger:  Свет=False, Климат=False
Trigger detection → 
AFTER 5s:        Свет=True,  Климат=True   ✅ REAL HARDWARE
Auto-resolve →   
AFTER 10s:       Свет=False, Климат=False  ✅ REAL HARDWARE
```

## Key Implementation Details

**ActuatorEngine** (`app/services/actuator_engine.py`):
- Listens for WS `actuator.command` events from DetectionEngine
- 7 actuator types: Tuya, Sonoff, Shelly, Tasmota, GPIO, MQTT, HTTP
- Queues commands with retry logic (3 attempts) and IP rediscovery for Tuya
- Direct hardware control via `BaseActuator` subclasses

**DetectionEngine** (`app/services/detection_engine.py`):
- `_trigger_alarm()` creates Alarm record with `match_details` (class, conf, color_fraction, bbox)
- Calls `_control_actuators(camera_id, True)` → emits WS `actuator.command` + calls ActuatorEngine directly
- `_resolve_alarm()` after `consecutive_clean >= auto_resolve_frames` → turns actuators OFF
- `_send_telegram_alarm()` sends annotated frame with inline keyboard (ack/silence/camera:view)

**Telegram Bot** (`app/services/telegram_bot.py`):
- Inline callbacks: `alarm:ack:{alarm_id}`, `alarm:silence:{alarm_id}`, `camera:view:{camera_id}`
- Routed in `_route_inline_callback()` → `_handle_alarm_ack()`, `_handle_alarm_silence()`, `_handle_camera_view()`
- Alarm photo uses `processed.annotated` (YOLO-annotated frame), NOT raw camera stream
- Commands: `/start`, `/menu`, `/notifiers`, `/alarm`, `/camera`, `/status`, `/test_notifier`, `/help`

## Known Issues (To Fix Next)

1. **Telegram bot 401 Unauthorized** — token in `.env` but bot not starting properly
2. **Alarms not persisted** — 50 in API but 0 in SQLite (different DB or in-memory)
3. **Indonesian stream** — no cars in frame currently (YOLO returns 0 detections)