# Quickstart: SuperGuard Backend + Frontend Stack

## Issue Encountered (Aug 2026)

### bcrypt 5.0.0 + passlib Compatibility
**Error**: `ValueError: password cannot be longer than 72 bytes` when using passlib with bcrypt 5.0.0
**Root Cause**: bcrypt 5.0.0 changed internal API; passlib 1.7.4 doesn't fully support it yet
**Fix**: Downgrade bcrypt to 4.0.1
```bash
pip3 install "bcrypt==4.0.1" --break-system-packages
```

## Quick Start Commands

### 1. Start Backend (FastAPI on :8080)
```bash
cd /home/thomas/SuperGuard/superguard-api
lsof -ti:8080 | xargs kill -9 2>/dev/null
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8080
```

### 2. Start Frontend (Vite on :3000)
```bash
cd /home/thomas/SuperGuard/superguard-dashboard
npx vite preview --host 0.0.0.0 --port 3000
```

### 3. Verify Health
```bash
curl http://localhost:8080/health
# {"status":"ok","version":"0.1.0"}

curl http://localhost:8080/api/v1/system/health
# {"status":"healthy","version":"0.1.0","database":"connected","redis":"connected","uptime_seconds":...,"cameras_online":1,"cameras_total":1,"active_alarms":0}
```

### 4. Authenticate
```bash
curl -X POST http://localhost:8080/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@stmaria.org","password":"admin123"}'
# Returns access_token + refresh_token
```

### 5. Test Key Endpoints (with token)
```bash
TOKEN=$(curl -s -X POST http://localhost:8080/api/v1/auth/login -H "Content-Type: application/json" -d '{"email":"admin@stmaria.org","password":"admin123"}' | python3 -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

# Sites
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/v1/sites

# Cameras
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/v1/sites/00bab373-4b0b-4a82-899b-316b493f0935/cameras

# Detectors
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/v1/sites/00bab373-4b0b-4a82-899b-316b493f0935/detectors

# Actuators
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/v1/sites/00bab373-4b0b-4a82-899b-316b493f0935/actuators

# Alarms
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/v1/sites/00bab373-4b0b-4a82-899b-316b493f0935/alarms
```

### 6. Test WebSocket
```bash
python3 -c "
import asyncio
import websockets
async def test():
    async with websockets.connect('ws://localhost:8080/api/v1/ws/00bab373-4b0b-4a82-899b-316b493f0935') as ws:
        msg = await ws.recv()
        print(f'Received: {msg}')
asyncio.run(test())
"
# Received: {"type": "connection.established", "payload": {"site_id": "..."}}
```

## Pre-populated Data (from DB)
| Entity | Count | Details |
|--------|-------|---------|
| Sites | 1 | "Тестовый сайт" (Jakarta, -6.1754, 106.8272) |
| Cameras | 1 | Indonesian Traffic Cam (HLS, online) |
| Detectors | 1 | YOLO Vehicle Detector (yolo11n.pt, classes [2,3,5,7]) |
| Actuators | 3 | Tuya smart plugs (all offline - test keys) |
| Alarms | 6 | 4 triggered, 2 resolved |

## Process Management
```bash
# List background processes
ps aux | grep -E 'uvicorn|vite'

# Kill specific
kill <PID>

# Kill all on ports
lsof -ti:8080,3000 | xargs kill -9 2>/dev/null
```