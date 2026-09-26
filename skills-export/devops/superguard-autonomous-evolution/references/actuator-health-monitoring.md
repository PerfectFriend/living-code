# Actuator Health Monitoring & Offline Recovery

## Overview

Complete actuator monitoring with automatic IP rediscovery via MAC/ARP, Tuya protocol testing, and Telegram alerts for extended offline periods.

## Architecture

### Components

| Component | File | Responsibility |
|-----------|------|----------------|
| ActuatorDiscovery | `actuator_health.py` | Ping, Tuya test, MAC/ARP rediscovery |
| ActuatorHealthMonitor | `actuator_health.py` | Background loop, offline tracking, alerts |
| API Endpoints | `actuators.py` | test, command, find-by-mac |
| Frontend | `Actuators.tsx` | Real-time UI, test button, auto-repair |

### Data Flow

```
Health Monitor (60s) → ActuatorDiscovery.check_and_rediscover() 
    → Ping host
    → If fail: Tuya protocol test
    → If fail: ARP discovery by MAC
    → If new IP found: Update DB, test Tuya
    → Update actuator.is_online, last_seen
    → Track consecutive failures
    → If 3 failures: Send Telegram alert
```

## ActuatorDiscovery Methods

```python
@staticmethod
def discover_ip_by_mac(mac: str) -> Optional[str]:
    """ARP discovery via `ip neigh show` or /proc/net/arp"""
    # Returns IP if MAC found in neighbor cache

@staticmethod
def ping_host(ip: str, timeout=2) -> bool:
    """ICMP ping"""

@staticmethod
def test_tuya_connection(config: ActuatorConfig, timeout=5) -> bool:
    """Full Tuya protocol test via tinytuya"""
    device = tinytuya.OutletDevice(dev_id, address, local_key, version)
    status = device.status()
    return status and 'dps' in status

@staticmethod
def get_tuya_status(config: ActuatorConfig, timeout=5) -> Optional[bool]:
    """Get actual on/off state (DPS '1')"""

@staticmethod
def set_tuya_state(config: ActuatorConfig, turn_on: bool, timeout=5) -> bool:
    """Set on/off via Tuya protocol"""

@classmethod
def check_and_rediscover(cls, config: ActuatorConfig) -> Dict[str, Any]:
    """Full check with IP rediscovery"""
    # Returns: {online, ip_changed, new_ip, method: 'tuya'|'rediscovered'|'failed'}
```

## Health Monitor Loop

```python
async def _run_loop(self, interval=60):
    while self._running:
        await self.check_all_actuators()  # Checks all enabled actuators
        await asyncio.sleep(interval)
```

### Offline Tracking

```python
self._offline_tracking[actuator_id] = {
    'offline_since': datetime,
    'alert_sent': bool,
    'consecutive_failures': int
}

# On online: reset all
# On offline: increment failures, set offline_since if None
# If failures >= 3 and not alert_sent: send Telegram alert
```

## API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/sites/{site_id}/actuators/{id}/test` | POST | Full test with rediscovery |
| `/sites/{site_id}/actuators/{id}/command` | POST | on/off/toggle via Tuya |
| `/sites/{site_id}/actuators/find-by-mac/{mac}` | GET | ARP discovery |
| `/sites/{site_id}/telegram/alert` | POST | Custom alert (frontend) |

### Test Endpoint Response

```json
{
  "status": "ok|offline",
  "message": "Actuator online|offline",
  "details": {
    "online": true,
    "ip_changed": false,
    "new_ip": null,
    "method": "tuya|rediscovered|failed"
  },
  "actual_state": true
}
```

## Frontend Integration (Actuators.tsx)

### State Management

```typescript
interface ActuatorState {
  testState: 'idle' | 'testing' | 'repair' | 'success' | 'fail';
  lastTestTime: number;
}
const [actuatorStates, setActuatorStates] = useState<Record<string, ActuatorState>>({});
```

### Auto-Repair (Every 2 min for offline actuators)

```typescript
useEffect(() => {
  const interval = setInterval(() => {
    actuators.forEach(actuator => {
      if (!actuator.is_online) {
        attemptRepair(actuator);  // MAC → ARP → IP update → test
      }
    });
  }, 120000);  // 2 minutes
}, [actuators]);
```

### Test Button Handler

```typescript
const handleTest = async (actuator: Actuator) => {
  setTestState('testing');
  const result = await api.testActuator(siteId, actuator.id);
  
  // Check details.online (not success!)
  if (result.details?.online === true) {
    setTestState('success');
  } else if (result.details?.method === 'rediscovered') {
    setTestState('repair');
  } else {
    setTestState('fail');
  }
};
```

### Online/Offline Indicators

```typescript
// Green for online (success variant)
<Badge variant={isOnline ? 'success' : 'destructive'}>
  {isOnline ? 'online' : 'offline'}
</Badge>

// success = green, destructive = red
```

## Telegram Alert Format

```html
🚨 <b>ACTUATOR LOST</b> 🚨

<b>Actuator:</b> Свет (6af8644d...)
<b>Site:</b> 00bab373...
<b>Last IP:</b> 192.168.1.129
<b>MAC:</b> d8:c8:0c:d6:45:6c
<b>Offline for:</b> 3+ minutes (3 consecutive failed checks)

⚠️ <b>Possible tampering detected</b> - someone may have deliberately
disconnected the actuator to disable security. Please investigate immediately.
```

## Offline Recovery Test Procedure

1. **Simulate offline**: Remove IP from actuator config (keep MAC)
2. **Observe**: Health monitor detects offline within 60s → red badge
3. **Auto-repair**: Frontend repair (2 min) + Health monitor (60s) try ARP
4. **Alert**: After 3 failed checks (3 min) → Telegram alert
4. **Simulate plug back**: Restore IP in config
5. **Verify**: Next health check finds IP, tests Tuya, green badge returns
6. **State sync**: `actual_state` updated to real on/off status

## Common Issues & Fixes

### Nested IP Config Bug
**Problem**: Config update accepted `{"ip": {"ip": "192.168.1.129"}}` instead of flat `{"ip": "192.168.1.129"}`
**Fix**: Always send flat config structure in API calls
```json
{"config": {"ip": "192.168.1.129", "mac": "...", ...}}
```

### Test Shows Fail When Online
**Problem**: Frontend checked `result.success` but API returns `result.details.online`
**Fix**: Check `result.details?.online === true`

### Port Conflicts
**Problem**: Multiple services on 8080/8000/8001
**Fix**: SuperGuard locked to 3000-3010 range:
- 3000: Dashboard
- 3001: API + WebSocket

## Configuration

### Actuator Config Schema

```json
{
  "mac": "d8:c8:0c:d6:45:6c",           // Required for auto-discovery
  "ip": "192.168.1.129",                // FLAT string, NOT nested
  "device_id": "bfd23bfc0bdd93b6904c3s",
  "local_key": "m+<ri=H[/r9./v;w",
  "version": 3.4,
  "port": 6668
}
```

### MAC Address Format
- Stored: `d8:c8:0c:d6:45:6c` (colon-separated, lowercase)
- ARP lookup: case-insensitive match
- Must match device's actual MAC

## Monitoring Metrics

| Metric | Threshold | Action |
|--------|-----------|--------|
| Ping timeout | >2s | Try Tuya test |
| Tuya test fail | Any | Try ARP rediscovery |
| Consecutive failures | ≥3 | Telegram alert |
| IP changed | Yes | Log, update DB, test new IP |
| Recovery after offline | On next check | Update status, sync actual_state |

## Files

- `app/services/actuator_health.py` — Core logic
- `app/api/v1/endpoints/actuators.py` — API endpoints
- `superguard-dashboard/src/pages/Actuators.tsx` — Frontend
- `superguard-dashboard/src/hooks/useApiData.ts` — Hooks