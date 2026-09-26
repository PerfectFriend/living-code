# Dashboard WebSocket Real-time Integration (Session 2026-08-23)

## Summary
Completed Task 5: Dashboard WebSocket real-time alarm/socket status updates. Both backend WebSocket hooks and frontend React components updated for real-time data flow.

---

## Backend: WebSocket Manager Integration

### ActuatorHealthMonitor → WebSocket Broadcast Pattern
In `app/services/actuator_health.py`, the monitor broadcasts status changes via RedisManager:

```python
# In _check_single_actuator after updating actuator.is_online:
if self.ws_manager and actuator.site_id:
    await self.ws_manager.broadcast(str(actuator.site_id), {
        "type": "actuator.status",
        "payload": {
            "actuatorId": str(actuator.id),
            "state": online,  # boolean
            "lastSeen": actuator.last_seen.isoformat() if online else None
        }
    })
```

### DetectionEngine → Actuator Commands
In `app/services/detection_engine.py`, actuator control emits WS events:

```python
async def _control_actuators(self, camera_id: str, on: bool):
    # Emit WS event that actuator manager will pick up
    if self.ws_manager and actuator.site_id:
        await self.ws_manager.broadcast(str(actuator.site_id), {
            "type": "actuator.command",
            "payload": {
                "actuator_id": actuator.id,
                "action": "on" if on else "off"
            }
        })
```

---

## Frontend: React WebSocket Hooks

### Specialized Hooks (`src/hooks/useWebSocket.ts`)

```typescript
export function useActuatorWebSocket(siteId: string, onActuatorUpdate: (actuator: any) => void) {
  const handlers = useMemo(() => {
    const h = new Map<string, (msg: any) => void>();
    h.set('actuator.status', (msg) => onActuatorUpdate(msg.payload));
    h.set('actuator.command', (msg) => onActuatorUpdate(msg.payload));
    return h;
  }, [onActuatorUpdate]);

  return useWebSocket({
    url: `ws://${window.location.hostname}:3001/ws/${siteId}`,
    handlers,
  });
}
```

### Dashboard Integration (`src/pages/Dashboard.tsx`)

```typescript
// WebSocket handlers
const handleAlarmUpdate = useCallback((msg: any) => {
  if (msg.payload) {
    setRecentAlarms(prev => {
      const existing = prev.findIndex(a => a.id === msg.payload.id);
      if (existing >= 0) { /* update */ }
      return [msg.payload, ...prev.slice(0, 4)];
    });
  }
}, []);

const handleCameraUpdate = useCallback(() => {
  refetchDashboard();  // Trigger full dashboard refresh
}, [refetchDashboard]);

const handleHealthUpdate = useCallback(() => {
  refetchDashboard();
}, [refetchDashboard]);

const handleLogUpdate = useCallback((msg: any) => {
  if (msg.payload) {
    setRecentLogs(prev => [msg.payload, ...prev.slice(0, 4)]);
  }
}, []);

// WebSocket connections
const alarmWs = useAlarmWebSocket(siteId, handleAlarmUpdate);
useCameraWebSocket(siteId, handleCameraUpdate);
const systemWs = useSystemWebSocket(siteId, handleHealthUpdate, handleLogUpdate);

// Update connection state indicators
useEffect(() => {
  setAlarmConnected(alarmWs.connected);
  setHealthConnected(systemWs.connected);
}, [alarmWs.connected, systemWs.connected]);
```

---

## Actuators Page Rewrite (`src/pages/Actuators.tsx`)

### Key Features Implemented

1. **Real-time Status via WebSocket** - Replaces polling
2. **State Machine for Test/Repair**:
   - `idle` → `testing` → `success`/`repair`/`fail`
   - Auto-repair after 2min timeout
   - Visual badges for each state
3. **Optimistic Toggle UI**:
   - Immediate UI update on button click
   - Server verification after 3s
4. **MAC-based IP Rediscovery** (via API test endpoint)
5. **Offline Actuator Auto-Repair** - Every 2 minutes

### State Interface
```typescript
interface ActuatorState {
  id: string;
  isOnline: boolean;
  lastStatus: boolean | null;
  lastSeen: string | null;
  testState: 'idle' | 'testing' | 'success' | 'repair' | 'fail';
  lastTestTime: number | null;
}
```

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

useActuatorWebSocket(siteId || '', handleActuatorUpdate);
```

---

## Build Verification

```bash
cd /home/thomas/SuperGuard/superguard-dashboard
npm run build
# ✓ built in 843ms - zero TypeScript errors
```

---

## Key Lessons

1. **WebSocket Connection State** - Store connection objects to access `.connected` property for UI indicators
2. **useCallback Dependencies** - Include `refetchDashboard` in dependency arrays for camera/health handlers
3. **TypeScript Strict Mode** - Use `_msg` prefix for unused callback parameters to avoid TS6133 errors
4. **Actuator State Machine** - Visual feedback during async operations prevents double-clicks and confusion
5. **Optimistic UI + Verification** - Immediate toggle with delayed server sync provides best UX

---

## Integration Test Commands

```bash
# Test WebSocket connection
wscat -c "ws://localhost:3001/ws/<site_id>?token=<jwt>"

# Test actuator command via API
curl -X POST "http://localhost:8080/api/v1/sites/<site_id>/actuators/<actuator_id>/command" \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"action": "on"}'

# Trigger test with rediscovery
curl -X POST "http://localhost:8080/api/v1/sites/<site_id>/actuators/<actuator_id>/test" \
  -H "Authorization: Bearer <token>"
```