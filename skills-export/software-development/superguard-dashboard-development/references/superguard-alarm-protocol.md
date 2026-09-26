# SuperGuard Alarm Protocol - Complete Implementation Guide

## Overview
Full alarm protocol from camera config → YOLO detection → color/zone filters → alarm trigger → actuator control → Telegram notification → auto-resolve.

## 1. Camera Configuration (DB)

```json
{
  "target": "red car zone 5",
  "zone": [3, 4, 5]  // rows, cols, cell
}
```

**Target parsing** (`parse_target_text`):
- `"red car zone 5"` → `classes=[2]`, `color_ranges=[red HSV]`, `description="red car zone 5"`
- Supports Russian: `"красный машина зона 7"` (feminine forms added: `красная`, `жёлтая`, `зелёная`, `синяя`, `белая`, `чёрная`)

## 2. Detection Pipeline (every 0.5s)

```
Frame → YOLO → Class Filter (car=2) → Zone Filter (cell 5) → Color Filter (red HSV) → Match
```

**Key components** (`detection_engine.py`):
- `YOLODetector` - Ultralytics YOLO, conf=0.35, imgsz=640
- `ColorFilter` - HSV range matching, returns fraction 0-1
- `ZoneFilter` - 3×4 grid, cell 5 = row 1, col 0 (left-middle)
- `DetectionPipeline` - runs all filters, returns `ProcessedFrame`

**Thresholds** (config):
- `detection_min_conf: 0.35`
- `detection_yellow_min_fraction: 0.15`
- `detection_require_frames: 2` (consecutive matches to trigger)
- `detection_auto_resolve_frames: 10` (clean frames to auto-resolve)

## 3. Alarm Trigger

When `consecutive_matches >= require_frames`:
1. Create `Alarm` record: `state=triggered`, `confidence`, `detection_class`, `color_fraction`
2. Set `camera_state.alarm_active = True`
3. **Fire actuators** via WS: `actuator.command` → `ActuatorEngine`
4. **Telegram notification** with annotated frame + inline buttons (Ack/Silence/View)

## 4. Actuator Control

**ActuatorEngine** (`actuator_engine.py`):
- Loads enabled actuators from DB
- Listens for WS `actuator.command` events
- Queue with retries (max 3), IP rediscovery for Tuya
- Supports: Tuya, Sonoff, Shelly, Tasmota, MQTT, HTTP, GPIO

**Binding**: `ActuatorBinding` links Camera → Actuator (optional Detector)

## 5. Auto-Resolve

When `consecutive_clean >= auto_resolve_frames`:
1. Find active alarm, set `state=resolved`, `resolved_at=now`
2. **Turn OFF bound actuators**
3. WS `alarm.resolved` event

## 6. API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/sites/{site_id}/alarms` | List alarms with filters |
| GET | `/api/v1/sites/{site_id}/alarms/{id}` | Alarm detail |
| POST | `/api/v1/sites/{site_id}/alarms/{id}/ack` | Acknowledge alarm |
| POST | `/api/v1/sites/{site_id}/alarms/{id}/silence` | Silence alarm |
| GET | `/api/v1/detection/state/{camera_id}` | Camera detection state |
| POST | `/api/v1/detection/trigger/{camera_id}` | Manual trigger |
| POST | `/api/v1/detection/cancel/{camera_id}` | Manual cancel |

## Deployment

```bash
# API server
cd /home/thomas/SuperGuard/superguard-api
uvicorn app.main:app --reload --port 3001

# Dashboard (separate)
cd /home/thomas/SuperGuard/superguard-dashboard
npm run build && npx serve -s dist -l 3000
```

## Test Suite

```bash
cd /home/thomas/SuperGuard/superguard-api
python3 ../test_alarm_protocol.py
```

Tests: target parsing, zone filter, color filter, pipeline filters