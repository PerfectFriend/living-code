# SuperGuard Integration Tests
Camera Monitoring + Alarms + Telegram Bot

## Overview
Integration test suite for SuperGuard backend connecting camera processing pipeline with:
- DetectionEngine → AlarmEngine → ActuatorEngine
- Telegram Bot (mobile admin/monitoring/reactions)
- Dashboard UI API integration

## Test Structure

### test_integration.py
Location: `/home/thomas/SuperGuard/superguard-core/tests/test_integration.py`

Contains pytest test classes for:
- `TestAuth` - Authentication (login, token validation)
- `TestSites` - Site CRUD operations
- `TestCameras` - Camera management + RTSP streaming
- `TestAlarms` - Manual alarm creation + listing
- `TestActuators` - Actuator plugin management
- `TestNotifiers` - Notifier configuration
- `TestWebSocket` - Real-time alarm events via WebSocket
- `TestFullPipeline` - End-to-end camera → detection → alarm pipeline
- `TestReports` - Daily summary report generation

## API Endpoints Tested

| Resource | Endpoints | Auth |
|----------|-----------|------|
| Auth | `POST /auth/login` | None |
| Sites | `GET /sites`, `POST /sites` | Bearer JWT |
| Cameras | `GET /sites/2/cameras`, `POST /sites/2/cameras` | Bearer JWT |
| Alarms | `GET /alarms`, `POST /alarms` | Bearer JWT |
| Actuators | `GET /sites/2/actuators` | Bearer JWT |
| Notifiers | `GET /sites/2/notifiers` | Bearer JWT |
| Reports | `POST /reports/daily` | Bearer JWT |
| WebSocket | `WS /ws/alarms/all` | Token query param |

## Test Patterns

### Authentication Flow
```python
async with http_session.post(f"{API_BASE}/auth/login",
                            data={"username": "admin@superguard.local", "password": "admin123"}):
    data = await resp.json()
    token = data["access_token"]
headers = {"Authorization": f"Bearer {token}"}
```

### Full Pipeline Test
1. Create alarm via `POST /alarms`
2. Verify alarm appears in `GET /alarms`
3. Subscribe to WebSocket `WS /ws/alarms/all`
4. Verify alarm event received

### Daily Report
```python
async with http_session.post(f"{API_BASE}/reports/daily",
                            headers=headers,
                            json={"date": "2026-08-20"}):
    assert resp.status in (200, 201)
```

## Running Tests

```bash
cd /home/thomas/SuperGuard/superguard-core
python -m pytest tests/test_integration.py -v --tb=short
```

Expected results:
- Auth tests: PASS (valid/invalid login)
- Site/Camera/Alarm/List tests: depend on backend routes
- WebSocket: requires running WS server
- Full pipeline: validates end-to-end flow

## Key Test Classes

### TestAuth
Validates login with correct credentials returns JWT token, and invalid credentials return 401.

### TestSites
Tests site listing and creation endpoints.

### TestCameras
Tests camera listing and RTSP camera creation.

### TestAlarms
Tests alarm creation and listing. Core alarm management.

### TestActuators
Tests actuator plugin listing for available plugins (mqtt, tuya_local, sonoff, shelly, tasmota).

### TestNotifiers
Tests notifier listing for alert delivery channels.

### TestWebSocket
Tests real-time WebSocket subscription to alarm events.

### TestFullPipeline
Validates the complete detection → alarm notification pipeline works end-to-end.

### TestReports
Validates daily report generation endpoint.

## Integration Points

### Telegram Bot Integration
- Bot receives alarm notifications via webhook or polling
- Bot commands for admin: `/status`, `/alarms`, `/silence`, `/test`
- Bot reactions: `/ack`, `/silence` on active alarms

### Dashboard API
- All endpoints under `/api/v1/`
- JWT auth with auto-refresh
- WebSocket at `WS /api/v1/ws?token=`
- i18n: EN/RU/ES locale switching

### Detection → Alarm Pipeline
1. Camera stream → DetectionEngine processes frames
2. Detection → AlarmEngine creates alarm record
3. Alarm → Notifiers send alerts (Telegram, Email, SMS)
4. Operator reacts via Dashboard or Telegram Bot

## Troubleshooting

### Common Issues
1. **404 on /auth/login** - Backend not running or wrong port
2. **401 on authenticated routes** - Invalid/missing JWT token
3. **404 on /sites** - API route not registered
4. **WebSocket connect failed** - WS server not running or token missing
5. **Actuator plugin not found** - Missing plugin configuration

### Debug Commands
```bash
# Check backend health
curl http://localhost:8080/health

# Login and get token
TOKEN=$(curl -s -X POST http://localhost:8080/auth/login -d "username=admin@superguard.local&password=admin123" | jq -r .access_token)

# Test authenticated endpoint
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/sites

# Check running processes
ps aux | grep superguard

# View logs
tail -f /tmp/superguard.log
```