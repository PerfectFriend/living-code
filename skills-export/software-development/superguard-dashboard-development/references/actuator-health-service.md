# ActuatorHealthMonitor Implementation Details

## Class Structure
```python
class ActuatorHealthMonitor:
    def __init__(self, db_session_factory):
        self.db_session_factory = db_session_factory
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._lock = threading.Lock()
        self._offline_tracking: Dict[str, Dict[str, Any]] = {}
```

## Key Methods

### `start(interval=60)`
Starts periodic health check loop. Creates asyncio task.

### `check_all_actuators()`
Iterates all enabled actuators, calls `_check_single_actuator()` for each.

### `_check_single_actuator(db, actuator)`
1. Extracts config from actuator.config JSON
2. Creates `ActuatorConfig` dataclass
3. Calls `ActuatorDiscovery.check_and_rediscover(config)`
4. Updates actuator.is_online, last_seen in DB
5. If IP changed, updates actuator.config with new IP
6. Calls `_update_offline_tracking()` for alert logic

### `_update_offline_tracking(actuator_id, online, name, config, db)`
Tracks consecutive failures. After 3 failures (3 minutes), sends Telegram alert via `_send_actuator_lost_alert()`.

### `test_actuator(actuator_id)`
Public method for API endpoint. Runs single check, returns result with `actual_state`.

## ActuatorDiscovery Methods

### `discover_ip_by_mac(mac)`
- Tries `ip neigh show` first
- Falls back to `/proc/net/arp`
- Returns IP string or None

### `ping_host(ip, timeout=2)`
Single ping with `-c 1 -W timeout`

### `test_tuya_connection(config, timeout=5)`
Creates `tinytuya.OutletDevice`, calls `status()`, checks for `dps` key

### `get_tuya_status(config, timeout=5)`
Returns actual on/off state from `dps['1']`

### `set_tuya_state(config, turn_on, timeout=5)`
Calls `device.set_status(turn_on, switch=1)`

### `check_and_rediscover(config)`
1. Ping current IP
2. If ping OK, test Tuya connection
3. If fails, discover IP by MAC
4. If new IP found and different, test it
5. Returns dict with `online`, `ip_changed`, `new_ip`, `method`

## Telegram Alert Format
```
🚨 <b>ACTUATOR LOST</b> 🚨

<b>Actuator:</b> {name} ({id[:8]}...)
<b>Site:</b> {site_id[:8]}...
<b>Last IP:</b> {ip}
<b>MAC:</b> {mac}
<b>Offline for:</b> 3+ minutes (3 consecutive failed checks)

⚠️ <b>Possible tampering detected</b> - someone may have deliberately
disconnected the actuator to disable security. Please investigate immediately.
```