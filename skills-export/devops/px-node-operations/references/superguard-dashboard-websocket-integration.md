# SuperGuard Dashboard WebSocket Integration (Session 2026-08-23)

## Summary
Implemented real-time WebSocket updates for SuperGuard dashboard and actuator management. This session completed Task 5 of the evolution plan.

---

## Backend WebSocket Event Types

### Actuator Events (from ActuatorHealthMonitor)
```python
# Status updates (periodic health check)
{"type": "actuator.status", "payload": {"actuatorId": "...", "state": true, "lastSeen": "..."}}

# Command confirmations (from DetectionEngine._control_actuators)
{"type": "actuator.command", "payload": {"actuator_id": "...", "action": "on"}}
```

### Alarm Events (from DetectionEngine)
```python
# Triggered
{"type": "alarm.triggered", "payload": {"alarm_id": "...", "camera_id": "...", "confidence": 0.95, ...}}

# Acknowledged
{"type": "alarm.acknowledged", "payload": {"alarm_id": "...", "acknowledged_by": "admin", "timestamp": "..."}}

# Resolved (auto or manual)
{"type": "alarm.resolved", "payload": {"alarm_id": "...", "resolve_type": "auto"}}
```

### Camera Events (from CameraHealthMonitor)
```python
{"type": "camera.status", "payload": {"camera_id": "...", "is_online": true, "last_seen": "..."}}
```

### System Events (from ActuatorHealthMonitor/CameraHealthMonitor)
```python
{"type": "system.health", "payload": {"status": "healthy", "uptime_seconds": ..., "active_alarms": ..., "cameras_online": ..., "cameras_total": ...}}
{"type": "system.log", "payload": {"level": "INFO", "logger": "detection", "message": "...", "created_at": "..."}}
```

---

## Frontend WebSocket Hooks

### Connection URL
```
ws://{hostname}:3001/ws/{site_id}?token={jwt}
```

### Specialized Hooks (from `src/hooks/useWebSocket.ts`)
```typescript
useAlarmWebSocket(siteId, onAlarmUpdate)       // alarm.triggered, alarm.acknowledged, alarm.resolved
useCameraWebSocket(siteId, onCameraUpdate)     // camera.status
useActuatorWebSocket(siteId, onActuatorUpdate) // actuator.status, actuator.command
useSystemWebSocket(siteId, onHealth, onLog)    // system.health, system.log
useSiteWebSocket(siteId, handlers)             // Generic with Map<string, handler>
```

### Usage Pattern (Dashboard.tsx)
```typescript
const alarmWs = useAlarmWebSocket(siteId, handleAlarmUpdate);
useCameraWebSocket(siteId, handleCameraUpdate);
const systemWs = useSystemWebSocket(siteId, handleHealthUpdate, handleLogUpdate);

// Access connection state for UI indicators
useEffect(() => {
  setAlarmConnected(alarmWs.connected);
  setHealthConnected(systemWs.connected);
}, [alarmWs.connected, systemWs.connected]);
```

---

## Actuators Page State Machine

### States
| State | Trigger | Visual | Auto-transition |
|-------|---------|--------|-----------------|
| `idle` | Initial / after success/fail | Normal test button | - |
| `testing` | User clicks Test | Spinner "Testing..." | → success / repair |
| `success` | Test passed | Green check "Success" | → idle (5s) |
| `repair` | Test failed → auto-repair | Yellow spin "Repairing..." | → success/fail (2min timeout) |
| `fail` | Repair failed / test failed | Red X "Fail" | → idle (5s) |

### WebSocket Handler
```typescript
const handleActuatorUpdate = useCallback((msg: any) => {
  const payload = msg.payload;
  if (payload.actuatorId && payload.state !== undefined) {
    setActuatorStates(prev => ({
      ...prev,
      [payload.actuatorId]: {
        ...prev[payload.actuatorId]!,
        isOnline: true,
        lastStatus: payload.state,
        lastSeen: new Date().toISOString(),
        testState: 'idle'
      }
    }));
  }
}, []);
```

---

## Telegram Bot Inline Keyboard (Already Implemented)

### Alarm Notification Buttons
```python
keyboard = [
    [InlineKeyboardButton("✅ Acknowledge", callback_data=f"alarm:ack:{alarm_id}")],
    [InlineKeyboardButton("🔕 Silence", callback_data=f"alarm:silence:{alarm_id}")],
    [InlineKeyboardButton("📷 Camera View", callback_data=f"camera:view:{camera.id}")]
]
```

### Callback Routing (`_route_inline_callback`)
```python
if data.startswith("alarm:ack:"):
    alarm_id = data.replace("alarm:ack:", "")
    await _handle_alarm_ack(query, alarm_id)
elif data.startswith("alarm:silence:"):
    alarm_id = data.replace("alarm:silence:", "")
    await _handle_alarm_silence(query, alarm_id)
elif data.startswith("camera:view:"):
    camera_id = data.replace("camera:view:", "")
    await _handle_camera_view(query, camera_id)
```

---

## Verification Commands

```bash
# Dashboard build
cd /home/thomas/SuperGuard/superguard-dashboard && npm run build
# ✓ built in 843ms - zero TypeScript errors

# Backend health
curl http://localhost:8080/api/v1/system/health

# WebSocket test
wscat -c "ws://localhost:3001/ws/<site_id>?token=<jwt>"
# Send: {"type": "actuator.status", "payload": {"actuatorId": "...", "state": true}}

# Actuator command
curl -X POST "http://localhost:8080/api/v1/sites/<site_id>/actuators/<id>/command" \
  -H "Authorization: Bearer <token>" \
  -d '{"action": "on"}'

# Test with rediscovery
curl -X POST "http://localhost:8080/api/v1/sites/<site_id>/actuators/<id>/test" \
  -H "Authorization: Bearer <token>"
```

---

## Key Patterns Learned

1. **Connection state via hook return** - WebSocket hooks return `{connected, error, send, disconnect, reconnect}` for UI indicators
2. **useCallback with refetch** - Dashboard handlers need `refetchDashboard` in deps to trigger refresh
3. **Optimistic updates + verification** - Actuator toggle updates UI immediately, verifies after 3s
4. **State machine for async ops** - Prevents double-clicks and provides clear user feedback
5. **Auto-repair scheduling** - `setTimeout` + `repairTimeoutRef` for 2min repair windows