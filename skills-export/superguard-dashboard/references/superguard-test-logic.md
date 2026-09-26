# SuperGuard Actuator Test Logic

## Test Success Condition

The `testActuator` API endpoint returns:
```json
{
  "status": "ok",
  "message": "Actuator online",
  "details": {
    "online": true,
    "ip_changed": false,
    "method": "tuya"
  },
  "actual_state": true
}
```

### Success Criterion

```ts
const isOnline = testResult.details?.online === true;
```

This checks the `details.online` boolean field. If `true`, the test succeeded.

### Failure Scenarios

| Condition | Result |
|-----------|--------|
| `testResult.details?.online === false` | `fail` state, бейдж красный |
| `testResult.details` is `undefined` | `fail` state |
| `testResult.status !== 'ok'` | `fail` state |
| Network error / timeout | `fail` state (caught in try/catch) |
| MAC not found via ARP | `fail` state (repair path) |

### Repair Path Logic

When `isOnline === false` (offline detected):

1. **Attempt repair**: Call `api.findDeviceByMac(siteId, mac)` to get new IP
2. **Update config**: `api.updateActuator(siteId, id, { config: { ...oldConfig, ip: newIp } })`
3. **Re-test**: `const testResult = await api.testActuator(siteId, id)`
4. **Check result**: `testResult.details?.online === true` → `success` state
5. **If still offline**: `testState: 'fail'` → Telegram alert after 3 failed checks

### Test State Machine

```
         +----------+
         |   idle   |
         +----------+
              |
              | trigger: test()
              v
         +----------+
         | testing  |
         +----------+
              |
              | test completes
              v
    +---------+---------+
    |                   |
  success               fail
    |                   |
    v                   v
 +----------+      +----------+
 |   idle   |      |   fail   |
 +----------+      +----------+
```

### Telegram Alert Threshold

- 3 consecutive failed `testState: 'fail'` checks → `api.sendTelegramAlert()` with type `actuator_offline`
- Alert sent after 3-minute window of persistent offline status
- Alert includes: actuator name, site ID, message about offline status

### Auto-Recovery After Fail

After `fail` state:
- System continues polling every 60 сек (health monitor)
- Frontend repair attempts every 2 мин
- When device comes back online → `testState: 'success'` → `idle` after 5 seconds
- Telegram alert is **not** re-sent if device recovers before 3-min threshold