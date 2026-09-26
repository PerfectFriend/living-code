# SuperGuard Backend Integration Guide

Session: 2026-08-20 (autonomous evolution + Telegram bot integration planning)

## Architecture Overview

The SuperGuard backend (from `SuperGuard_backup_2026-08-16_1406/superguard-core/`) is a complete event-driven surveillance stack:

```
┌─────────────────────────────────────────────────────────────────┐
│                    FASTAPI APP (superguard_core)                │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │ CameraManager│──▶│DetectionEngine│──▶│ AlarmEngine  │          │
│  │  (RTSP/ONVIF)│   │  (YOLO/ONNX)  │   │ (lifecycle)  │          │
│  └──────────────┘  └──────────────┘  └──────┬───────┘          │
│         │                   │                │                  │
│         ▼                   ▼                ▼                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              REDIS EVENT BUS (Streams)                    │   │
│  │  CAMERA_FRAMES | DETECTIONS | ALARMS_EVENTS | ACTUATORS   │   │
│  └──────────────────────────────────────────────────────────┘   │
│         │                   │                │                  │
│         ▼                   ▼                ▼                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │ActuatorEngine│  │ RecordingSvc │  │TelegramNotifier│       │
│  │  (Tuya/MQTT) │  │  (HLS/MP4)   │  │  (Polling)   │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
└─────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────┐
│                    REACT DASHBOARD (superguard-dashboard)       │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │
│  │ Camera   │ │Detector  │ │Actuator  │ │Notifier  │           │
│  │  Live    │ │ Config   │ │ Control  │ │ Telegram │           │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘           │
│         │           │           │           │                    │
│         └───────────┴───────────┴───────────┘                    │
│                         │                                         │
│              REST API + WebSocket (/ws/system, /ws/alarms)      │
└─────────────────────────────────────────────────────────────────┘
```

## Key Services (from backup)

### CameraManager (`services/camera_manager.py`)
- Manages RTSP/ONVIF/JPG/HLS cameras via plugin system
- Frame reading loop with reconnection logic
- Publishes frames to `CAMERA_FRAMES` stream
- PTZ control, snapshot, discovery

### DetectionEngine (`services/detection_engine.py`)
- Loads detector plugins (YOLO ONNX, motion, custom)
- Subscribes to camera frames via Redis stream
- Runs detection pipelines per detector
- Publishes `DETECTIONS` events with class, confidence, bbox

### AlarmEngine (`services/alarm_engine.py`)
- Alarm lifecycle: ACTIVE → ACKNOWLEDGED → RESOLVED/FALSE_POSITIVE
- Cooldown suppression, auto-cancel timers
- Actuator triggering on alarm creation
- Notification rules engine (Telegram, Email, Webhook, MQTT, etc.)
- Publishes `ALARMS_EVENTS`

### ActuatorEngine (`services/actuator_engine.py`)
- Command queue with retry + Tuya rediscovery
- ON/OFF/Toggle commands
- State sync from hardware
- Publishes `ACTUATORS` events

### TelegramNotifierPlugin (`plugins/notifiers/telegram.py`)
- **Long polling** for updates (getUpdates)
- **Commands**: `/start`, `/help`, `/alarm`, `/cameras`, `/actuators`
- **Inline callbacks**: Acknowledge/Resolve/FalsePositive alarms, Actuator ON/OFF
- **Media**: Sends annotated frames (base64) as photos
- **Auth**: `allowed_users` list (chat IDs)

## Integration Points

### 1. Dashboard API Client (`src/hooks/useApiData.ts`)
All hooks already implemented:
- `useCameras`, `useDetectors`, `useActuators`, `useAlarms`, `useNotifiers`
- `useSystemHealth`, `useSystemLogs`, `useSystemVersion`
- WebSocket: `useWebSocket` for `/ws/system`, `/ws/alarms/all`

### 2. WebSocket Real-time
- `/ws/system` — health, logs
- `/ws/alarms/all` — alarm events (created, acknowledged, resolved)

### 3. Telegram ↔ Dashboard Sync
Both query same API endpoints. WebSocket pushes to both UI and Bot.
Shared state via Redis event bus.

## Required API Endpoints (verified in backup)

| Resource | Endpoints |
|----------|-----------|
| Auth | `POST /auth/login`, `POST /auth/refresh`, `GET /auth/me` |
| Sites | `GET/POST /sites`, `GET/PATCH/DELETE /sites/:id` |
| Cameras | `GET/POST /sites/:siteId/cameras`, `PATCH/DELETE /sites/:siteId/cameras/:id`, `POST /test`, `POST /snapshot`, `POST /bindings` |
| Detectors | `GET/POST /sites/:siteId/detectors`, `PATCH/DELETE /sites/:siteId/detectors/:id`, `POST /test` |
| Actuators | `GET/POST /sites/:siteId/actuators`, `PATCH/DELETE /sites/:siteId/actuators/:id`, `POST /command`, `POST /test` |
| Alarms | `GET /sites/:siteId/alarms`, `POST /ack`, `POST /resolve`, `GET /media` |
| Notifiers | `GET/POST /sites/:siteId/notifiers`, `DELETE /sites/:siteId/notifiers/:id`, `POST /test` |
| System | `GET /system/health`, `GET /system/version`, `GET /system/logs`, `POST /backup`, `POST /restore`, `POST /ping`, `POST /scan-mac` |

## Deployment

### Docker Compose (from backup)
```yaml
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_DB: superguard
      POSTGRES_USER: superguard
    volumes:
      - pgdata:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes
    volumes:
      - redisdata:/data

  backend:
    build: ./superguard-core
    ports:
      - "8080:8080"
    environment:
      - DATABASE_URL=postgresql://superguard:***@postgres/superguard
      - REDIS_URL=redis://redis:6379
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
      - TELEGRAM_ALLOWED_USERS=123456789,987654321
    depends_on: [postgres, redis]

  dashboard:
    build: ./superguard-dashboard
    ports:
      - "4173:4173"
    environment:
      - VITE_API_URL=http://backend:8080
      - VITE_WS_URL=ws://backend:8080/ws
    depends_on: [backend]
```

## Configuration (`config.yaml`)
```yaml
database_url: "postgresql://superguard:pass@localhost/superguard"
redis_url: "redis://localhost:6379"
storage_path: "./storage"
host: "0.0.0.0"
port: 8080
debug: false
workers: 4
cors_origins:
  - "http://localhost:5173"
  - "http://localhost:4173"
```

## Build & Run

### Backend
```bash
cd superguard-core
pip install -r requirements.txt  # fastapi, uvicorn, redis, sqlalchemy, onnxruntime, opencv, aiohttp, python-telegram-bot
alembic upgrade head
uvicorn superguard_core.main:app --host 0.0.0.0 --port 8080
```

### Dashboard
```bash
cd superguard-dashboard
pnpm install
pnpm build
pnpm preview  # production preview on :4173
```

## Health Checks
```bash
# API health
curl http://localhost:8080/api/v1/system/health

# Auth test
TOKEN=$(curl -s -X POST http://localhost:8080/api/v1/auth/login -H "Content-Type: application/json" -d '{"email":"test@superguard.com","password":"testpass123"}' | jq -r .access_token)
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/v1/sites

# Dashboard
curl http://localhost:4173
```

## Common Pitfalls

### 1. Camera Frame Publishing
DetectionEngine subscribes to `CAMERA_FRAMES` stream with consumer group `detection-{site_id}-{detector_id}`. Frames must include `camera_id` in payload.

### 2. YOLO ONNX Input Shape
Model expects NCHW format. Preprocessing: resize → pad → normalize → CHW → batch dim.

### 3. Alarm Cooldown
Detector config `alarm_cooldown` (seconds) prevents duplicate alarms. Default 30s.

### 4. Telegram Bot Authorization
`allowed_users` list in config. Unauthorized users get "🚫 Unauthorized" response.

### 5. Actuator Retry + Rediscovery
Tuya plugins support IP rediscovery via ARP. Config: `actuator_retry_attempts`, `actuator_retry_delay`, `actuator_rediscovery_enabled`.

### 6. WebSocket Auth
Token passed as query param: `ws://localhost:8080/ws/alarms/all?token=<jwt>`

### 6. Backend Service Startup Order
Main.py starts services in order:
1. CameraManager → 2. DetectionEngine → 3. ActuatorEngine → 4. AlarmEngine (needs actuator_engine) → 5. RecordingService

## Testing Pipeline

```bash
# 1. Start backend
cd superguard-core && uvicorn superguard_core.main:app

# 2. Verify health
curl http://localhost:8080/api/v1/system/health

# 3. Login & get token
TOKEN=$(curl -s -X POST http://localhost:8080/api/v1/auth/login ... | jq -r .access_token)

# 4. Create site, camera, detector, actuator
curl -H "Authorization: Bearer $TOKEN" -X POST http://localhost:8080/api/v1/sites ...

# 5. Start camera RTSP → check CAMERA_FRAMES stream
redis-cli XREAD STREAMS CAMERA_FRAMES 0

# 6. Trigger detection → check DETECTIONS stream

# 7. Verify alarm → check ALARMS_EVENTS + Telegram notification

# 8. Dashboard preview
cd ../superguard-dashboard && pnpm preview
```