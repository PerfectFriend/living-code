# Session 2026-08-22 Lessons Learned

## Critical Pitfalls & Fixes Discovered

### 1. Actuator Engine Not Auto-Invoked from DetectionEngine
**Symptom**: Alarms trigger but actuators don't execute (last_status unchanged)
**Cause**: DetectionEngine emits WS `actuator.command` but no ActuatorEngine subscribes
**Fix**: Created ActuatorEngine (`actuator_engine.py`) with:
- Background command worker with retry logic (3 attempts)
- IP rediscovery for Tuya via ARP/MAC
- Direct queue_command() call from DetectionEngine._control_actuators()
- 7 actuator types: Tuya, Sonoff, Shelly, Tasmota, GPIO, MQTT, HTTP
- Loads from DB with Fernet decryption of sensitive fields

### 2. Auto-Resolve Not Returning Actuators to Original State
**Symptom**: Alarms auto-resolve after clean frames, but actuators stay OFF
**Cause**: _resolve_alarm calls _control_actuators(camera_id, False) but DetectionEngine consecutive_clean logic not firing
**Fix**: Check detection_auto_resolve_frames (5) vs detect_every (0.5s) — need 5 consecutive clean frames (2.5s). Verify consecutive_clean increment in _process_camera when has_matches=False.

### 3. ProcessedFrame Dataclass Mismatch in manual_trigger
**Symptom**: `TypeError: ProcessedFrame.__init__() got an unexpected keyword argument 'original'`
**Cause**: manual_trigger used `original=` param but dataclass expects `frame=`
**Fix**: Use correct field names: `frame=`, `annotated=`, `detections=`, `matches=`, `all_detections=`, `timestamp=`

### 4. Logger Not Defined in detection_engine.py
**Symptom**: `NameError: name 'logger' is not defined` after adding logging calls
**Cause**: Missing `import logging` and `logger = logging.getLogger(__name__)`
**Fix**: Add at top of file with other imports

### 5. Detection Target Parsing for "red car zone 5"
**Symptom**: Camera config `target: "red car zone 5"` not parsed correctly
**Cause**: parse_target_text() didn't handle "red" keyword or "zone N" pattern
**Fix**: Updated parse_target_text() to extract color ranges for "red"/"красный" and zone number

## Configuration Values That Worked
- detection_detect_every: 0.5 (seconds between detections)
- detection_auto_resolve_frames: 5 (consecutive clean frames)
- detection_require_frames: 2 (consecutive matches to trigger)
- YOLO confidence: 0.1 (low for traffic cam)
- Zone: 3x3 grid, cell 5 (center)

## Test Results
- Trigger endpoint: `/api/v1/detection/trigger/{camera_id}` ✅
- Actuators respond to manual trigger: last_status True→False ✅
- Auto-resolve: Still not working (alarms stuck in triggered state)