# Tuya Integration Patterns (tinytuya)

## Device Configuration
```python
device = tinytuya.OutletDevice(
    dev_id=config.device_id,      # From Tuya app / device config
    address=config.ip,            # Current LAN IP
    local_key=config.local_key,   # Encryption key from Tuya app
    version=config.version        # Usually 3.3 or 3.4
)
device.set_socketPersistent(False)
device.set_socketTimeout(timeout)  # Critical: prevents hanging
```

## DPS (Data Point) Mapping
| DPS Key | Function | Type |
|---------|----------|------|
| `1` | Main switch (on/off) | Boolean |
| `2` | USB port (if present) | Boolean |
| `18` | Power consumption (W) | Integer (divide by 10) |
| `19` | Voltage (V) | Integer (divide by 10) |
| `20` | Current (mA) | Integer |

## Status Reading
```python
status = device.status()
if status and 'dps' in status:
    is_on = bool(status['dps'].get('1', False))
    power_w = status['dps'].get('18', 0) / 10.0
    return is_on, power_w
```

## State Change
```python
# Turn on/off
result = device.set_status(True, switch=1)  # switch=1 for main outlet
result = device.set_status(False, switch=1)
```

## Timeout Handling
- **Always set socket timeout**: `device.set_socketTimeout(5)` (5 seconds)
- **Non-persistent sockets**: `device.set_socketPersistent(False)` — new connection each call
- **Catch all exceptions**: Network errors, timeouts, invalid responses all raise

## Common Issues
| Issue | Solution |
|-------|----------|
| Device not responding | Check IP via ARP scan (`ip neigh show`) |
| `local_key` changed | Re-pair in Tuya app, update config |
| `version` mismatch | Try 3.3, 3.4, 3.5 |
| Multiple outlets | Use `switch=1`, `switch=2`, etc. |

## Local LAN Only
- No cloud dependency
- Works offline if device and server on same subnet
- Requires device to be on same LAN segment (no VLAN isolation)