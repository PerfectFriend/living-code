# SuperGuard WebSocket JWT Authentication

## Overview
WebSocket connections require JWT token validation before accepting the connection. This prevents unauthorized access to real-time events (alarms, camera status, actuator state, detection stats, system health).

## Implementation

### Endpoint: `/api/v1/ws/{site_id}`

```python
@router.websocket("/ws/{site_id}")
async def websocket_endpoint(websocket: WebSocket, site_id: str):
    # Validate JWT token from query params BEFORE accepting connection
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4401, reason="Missing token")
        return
    
    from app.core.security import decode_token
    payload = decode_token(token)
    if not payload:
        await websocket.close(code=4401, reason="Invalid token")
        return
    
    # Token valid - accept connection
    await manager.connect(websocket, site_id)
    try:
        await websocket.send_text(json.dumps({
            "type": "connection.established",
            "payload": {"site_id": site_id}
        }))
        
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            if msg.get("type") == "ping":
                await websocket.send_text(json.dumps({"type": "pong", "payload": {}}))
                
    except WebSocketDisconnect:
        manager.disconnect(websocket, site_id)
    except Exception:
        manager.disconnect(websocket, site_id)
```

## Client Connection

Frontend connects with token in query string:
```javascript
const ws = new WebSocket(`ws://localhost:3001/ws/${siteId}?token=${accessToken}`);
```

## WebSocket Close Codes
- `4401` - Missing or invalid JWT token (custom code)
- Standard codes for other disconnects

## Testing

### Without Token (should fail with 4401)
```bash
curl --include --no-buffer -H "Connection: Upgrade" \
  -H "Upgrade: websocket" \
  -H "Sec-WebSocket-Version: 13" \
  -H "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==" \
  "http://localhost:3001/api/v1/ws/00bab373-4b0b-4a82-899b-316b493f0935"
```

### With Valid Token
```bash
TOKEN=$(curl -s -X POST http://localhost:3001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"BabaYaga#878"}' | jq -r .access_token)

# Use wscat or similar WebSocket client
wscat -c "ws://localhost:3001/api/v1/ws/00bab373-4b0b-4a82-899b-316b493f0935?token=$TOKEN"
```

## Connection Manager
In-memory connection manager (`ConnectionManager` class) tracks connections per site_id. For multi-worker deployments (workers=2), Redis pub/sub is needed (Phase 3).

## Event Types Broadcasted
- `alarm.triggered` - New alarm with payload
- `alarm.acknowledged` - Alarm acknowledged by user
- `alarm.resolved` - Alarm resolved
- `camera.status` - Camera online/offline
- `actuator.status` - Actuator state/power change
- `detection.stats` - FPS, detection counts
- `system.health` - System health metrics

## Helper Functions for Broadcasting
```python
async def broadcast_alarm(site_id: str, alarm_data: dict):
    await manager.broadcast(site_id, {"type": "alarm.triggered", "payload": alarm_data})

async def broadcast_camera_status(site_id: str, camera_id: str, is_online: bool):
    await manager.broadcast(site_id, {
        "type": "camera.status",
        "payload": {"cameraId": camera_id, "isOnline": is_online}
    })

async def broadcast_actuator_status(site_id: str, actuator_id: str, state: bool, power: float = None):
    await manager.broadcast(site_id, {
        "type": "actuator.status",
        "payload": {"actuatorId": actuator_id, "state": state, "power": power}
    })
```