# Tuya Actuator Discovery & Control Workflow

## Problem
Tuya smart plugs get new DHCP IPs after router restart. Dashboard showed them offline with fake configs (MAC `aa:bb:cc:dd:ee:00/ff`, test keys).

## Solution

### 1. Find Real Config
```bash
# Search project for device IDs
grep -r "bfd23bfc0bdd93b6904c" /home/thomas/SuperGuard/

# Found in sguard.env.backup:
# plug1: MAC d8:c8:0c:d6:45:6c, key m+<ri=H[/r9./v;w, device_id bfd23bfc0bdd93b6904c3s, IP 192.168.1.129
# plug2: MAC d8:c8:0c:d6:63:51, key v[M.[|`MXci/^R6}, device_id bfbb8aef4f24f1e958yzxr, IP 192.168.1.142
```

### 2. Discover Current IPs via ARP
```bash
# Ping sweep to populate ARP cache
for i in {1..254}; do ping -c 1 -W 1 192.168.1.$i >/dev/null 2>&1; done

# Check ARP for known MACs
ip neigh show | grep "d8:c8:0c:d6"

# Results:
# 192.168.1.129 -> d8:c8:0c:d6:45:6c (plug1)
# 192.168.1.128 -> d8:c8:0c:d6:63:51 (plug2, IP changed from .142)
```

### 3. Update DB with Real Config
```python
# PATCH /api/v1/sites/{site_id}/actuators/{actuator_id}
{
  "config": {
    "ip": "192.168.1.129",
    "device_id": "bfd23bfc0bdd93b6904c3s",
    "local_key": "m+<ri=H[/r9./v;w",
    "version": 3.4,
    "port": 6668,
    "mac": "d8:c8:0c:d6:45:6c"
  }
}
```

### 4. Test & Verify
```bash
# Test endpoint triggers rediscovery via ActuatorDiscovery.check_and_rediscover()
POST /sites/{site_id}/actuators/{actuator_id}/test
# Returns: {"status": "ok", "details": {"online": true, "method": "tuya"}, "actual_state": false}

# Command ON/OFF
POST /sites/{site_id}/actuators/{actuator_id}/command
{"action": "on"}  # Returns: {"status": "ok", "new_state": true}
```

### 5. Auto-Rediscovery (Health Monitor)
- Runs every 60s via `ActuatorHealthMonitor`
- `ActuatorDiscovery.check_and_rediscover()` pings IP, then tries MAC→ARP lookup
- Updates DB config automatically if IP changed
- Sends Telegram alert after 3 consecutive failures (3 minutes)

## Key API Endpoints
- `GET /sites/{site_id}/actuators` - list with online status
- `POST /sites/{site_id}/actuators/{id}/test` - test + rediscovery
- `POST /sites/{site_id}/actuators/{id}/command` - on/off/toggle
- `GET /sites/{site_id}/actuators/find-by-mac/{mac}` - ARP lookup

## Files Involved
- `superguard-api/app/services/actuator_health.py` - discovery + health monitor
- `superguard-api/app/api/v1/endpoints/actuators.py` - REST endpoints
- `superguard-dashboard/src/pages/Actuators.tsx` - UI with polling, auto-repair, test buttons