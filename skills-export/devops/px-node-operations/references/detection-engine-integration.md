# Detection Engine Integration - SuperGuard API

## Overview
Integrated the legacy SuperGuard detection pipeline (YOLO-based) into the new FastAPI backend as a background service.

## Files Created/Modified

### New Files
- `superguard-api/app/services/detection_engine.py` - Main detection service
- `superguard-api/app/api/v1/endpoints/detection.py` - Detection control endpoints
- `superguard-api/app/api/v1/__init__.py` - Added detection router

### Modified Files
- `superguard-api/app/core/config.py` - Added detection configuration parameters
- `superguard-api/app/main.py` - Added detection engine startup/shutdown in lifespan

## Key Features

### Background Processing
- Runs in separate thread using `threading.Thread`
- Uses asyncio event loop within the thread for DB operations
- Processes frames from all enabled cameras at configurable intervals (`detection_detect_every`)
- Uses legacy detection pipeline components:
  - `YOLODetector` (yolo11n.pt)
  - `ColorFilter` (for target color filtering)
  - `ZoneFilter` (for zone-based detection)
  - `DetectionPipeline` (orchestrator)

### Alarm Logic
- Trigger detection requires `detection_require_frames` consecutive matches (default: 2)
- Auto-resolve after `detection_auto_resolve_frames` clean frames (default: 10)
- Creates Alarm records in DB with metadata
- Sends WebSocket events:
  - `detection.stats` - per-frame detection statistics
  - `alarm.triggered` - when alarm activates
  - `alarm.resolved` - when alarm auto-resolves or manually cleared
  - `actuator.command` - to turn bound actuators on/off

### Actuator Control
- Reads camera-actuator bindings from `actuator_bindings` table
- Sends `actuator.command` WS events (actuator_id, action: on/off)
- Requires separate actuator control service to execute commands

### Telegram Integration
- Placeholder for `_send_telegram_alarm` method
- Sends annotated frame + alarm details to Telegram chat
- Uses bot token and chat ID from configuration

### Configuration
Added to `Settings` class:
- `detection_detect_every`: seconds between detections (0.5)
- `detection_update_every`: seconds between frame updates (2.0)
- `detection_min_conf`: YOLO confidence threshold (0.35)
- `detection_yellow_min_fraction`: min color fraction for match (0.15)
- `detection_auto_resolve_frames`: clean frames to auto-resolve (10)
- `detection_require_frames`: consecutive matches to trigger alarm (2)
- `telegram_bot_token`: Telegram bot token
- `telegram_chat_id`: Telegram chat ID
- `telegram_enabled`: Enable/disable Telegram notifications

## Usage

### Start/Stop
- Automatically started via FastAPI lifespan event
- Manual control available through DetectionEngine instance

### API Endpoints
- `GET /api/v1/detection/state/{camera_id}` - Get detection state for camera
- `POST /api/v1/detection/trigger/{camera_id}` - Manually trigger alarm
- `POST /api/v1/detection/cancel/{camera_id}` - Manually cancel alarm

### Detection State
Returns:
- `camera_id`, `camera_name`
- `alarm_active`: bool
- `consecutive_matches`: int
- `consecutive_clean`: int
- `last_frame_time`: timestamp
- `has_pipeline`: bool
- `zone`: string description
- `target`: string description

## Dependencies
- OpenCV (`cv2`) for frame capture
- NumPy for array operations
- Legacy SuperGuard modules (imported via sys.path modification)
- YOLO model (yolo11n.pt) - must be available in working directory or specified in Detector.model_path

## Known Issues & TODO
1. Actuator command execution: Need separate service to listen for `actuator.command` WS events and execute via tinytuya
2. Telegram integration: Implement `_send_telegram_alarm` using python-telegram-bot
3. Dynamic config updates: Currently camera config (zone/target) only loaded at startup - need to handle WS updates
4. Error handling: Improve frame capture retry logic for intermittent streams
5. Performance: Consider frame downscaling optimization and batch processing