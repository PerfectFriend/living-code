# Alarm Protocol Reference

## Complete Alarm Flow

### 1. Camera Configuration
```json
{
  "target": "red car zone 5",
  "zone": [3, 4, 5]
}
```
- `target`: Free-text parsed by `parse_target_text()` → class + HSV color ranges
- `zone`: [rows, cols, cell] for ZoneFilter (3×4 grid, cell 1-12)

### 2. Target Parsing (Russian/English)
`parse_target_text()` in `detection_engine.py` handles:
- **Classes**: car/машина/авто → class 2, person/человек → class 0, etc.
- **Colors**: red/красный/красная/красное → HSV ranges [0,100,100]-[10,255,255] + [170,100,100]-[180,255,255]
- **Zones**: "zone 5" / "зона 5" → stored in target.description

### 3. Detection Pipeline
```
YOLO detect → Class filter → Zone filter → Color filter → Match
```
- `require_frames=2` consecutive matches → Alarm triggered
- `auto_resolve_frames=10` clean frames → Auto-resolve

### 4. Alarm Trigger
- Creates `Alarm` record with `state=triggered`
- Sets `alarm_active=True` on camera state
- Activates bound actuators via WS `actuator.command`
- Sends Telegram with annotated frame + inline keyboard (Acknowledge/Silence/View)

### 5. Actuator Control
- WS message → ActuatorEngine queue → Hardware ON
- Supports: Tuya, Sonoff, Shelly, Tasmota, MQTT, HTTP, GPIO
- Retry logic with IP rediscovery for Tuya

### 6. Auto-Resolve
- After `auto_resolve_frames` clean frames:
- Alarm `state=resolved`, `resolved_at=now`
- Actuators OFF
- WS `alarm.resolved` broadcast

## Key Settings (config.py)
```python
detection_detect_every: float = 0.5      # seconds between detections
detection_min_conf: float = 0.35         # YOLO confidence threshold
detection_yellow_min_fraction: float = 0.15  # min color match
detection_require_frames: int = 2        # consecutive matches to trigger
detection_auto_resolve_frames: int = 10  # clean frames to auto-resolve
```