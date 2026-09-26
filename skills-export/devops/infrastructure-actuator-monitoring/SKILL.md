---
name: infrastructure-actuator-monitoring
description: Actuator monitoring with ARP IP rediscovery & tamper alerts.
trigger: When building actuator health monitoring with ARP IP rediscovery and tamper alerts.
---

# Infrastructure Actuator Monitoring

## Overview
Class-level skill for building actuator health monitoring systems that:
- Periodically check actuator connectivity (keep-alive)
- Auto-rediscover IP addresses via MAC/ARP when devices go offline
- Send Telegram alerts after configurable offline threshold (tamper detection)
- Provide API endpoints for manual testing with same logic

## Architecture Components

### 1. ActuatorDiscovery (stateless utilities)
- `discover_ip_by_mac(mac)` — ARP lookup via `ip neigh show` → `/proc/net/arp` fallback
- `ping_host(ip)` — ICMP reachability check
- `test_tuya_connection(config)` — Protocol-level test via tinytuya
- `check_and_rediscover(config)` — Orchestrates: ping → Tuya → ARP discovery → test new IP

### 2. ActuatorHealthMonitor (background service)
- Runs in FastAPI lifespan, checks every 60s
- Tracks `consecutive_failures` per actuator
- After 3 failures (3 min) → sends Telegram alert via site notifiers
- Resets tracking on recovery
- Updates `actuator.is_online`, `last_seen`, `config.ip` in DB

### 3. API Integration
- `/actuators/{id}/test` endpoint uses same monitor logic
- Returns `{status, message, details: {online, ip_changed, new_ip, method}}`

### 4. Telegram Alert Format
```html
🚨 <b>ACTUATOR LOST</b> 🚨

<b>Actuator:</b> {name} ({id[:8]}...)
<b>Site:</b> {site_id[:8]}...
<b>Last IP:</b> {ip}
<b>MAC:</b> {mac}
<b>Offline for:</b> 3+ minutes (3 consecutive failed checks)

⚠️ <b>Possible tampering detected</b> - someone may have deliberately
disconnected the actuator to disable security. Please investigate immediately.
```

## Implementation Patterns

### FastAPI Lifespan Integration
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    monitor = ActuatorHealthMonitor(get_db)
    app.state.actuator_monitor = monitor
    await monitor.start(interval=60)
    yield
    await monitor.stop()
```

### ARP Discovery (Linux)
```python
# Primary: ip neigh show
result = subprocess.run(['ip', 'neigh', 'show'], capture_output=True, text=True, timeout=5)
# Parse lines with 'lladdr' for MAC → IP mapping

# Fallback: /proc/net/arp
with open('/proc/net/arp') as f:
    for line in f:
        parts = line.split()
        if len(parts) >= 4 and parts[3].lower() == mac.lower():
            return parts[0]
```

### Offline Tracking with Alert Threshold
```python
_offline_tracking: Dict[str, Dict] = {}  # actuator_id -> {offline_since, alert_sent, consecutive_failures}

async def _update_offline_tracking(self, actuator_id, online, name, config, db):
    if online:
        tracking['consecutive_failures'] = 0
        tracking['alert_sent'] = False
    else:
        tracking['consecutive_failures'] += 1
        if tracking['consecutive_failures'] >= 3 and not tracking['alert_sent']:
            tracking['alert_sent'] = True
            asyncio.create_task(self._send_actuator_lost_alert(...))
```

## React Dashboard Integration

### i18n (EN/RU/ES)
- `src/i18n.ts` with `translations[locale][key]` structure
- `getBrowserLocale()` for auto-detect
- Language selector in sidebar (persists to localStorage)
- `t(locale, key)` helper for components

### Stream Viewer Page
- Route: `/stream/:cameraId?url=<rtsp_url>`
- HLS.js for MediaMTX HLS playback (`http://localhost:8888/{cameraId}/index.m3u8`)
- Fallback: direct RTSP link for VLC
- Opens in new window via `window.open()`

## Pitfalls & Fixes

| Issue | Fix |
|-------|-----|
| CORS blocks dashboard login | Add `http://localhost:5173` to `CORS_ORIGINS` in `.env` |
| Dashboard shows "Internal Server Error" on `/dashboard` | API server crashed — check `lifespan` startup, restart uvicorn |
| Actuator test returns placeholder | Replace with real `ActuatorHealthMonitor.test_actuator()` call |
| ARP discovery fails on non-Linux | Add platform check, document Linux-only |
| Telegram alert not sending | Verify notifier config has `bot_token` and `chat_id`; check `Notifier.type == 'telegram'` |
| HLS stream not playing | Ensure MediaMTX running on :8888; check CORS on HLS endpoint |

## Related Files
- `app/services/actuator_health.py` — Core monitoring service
- `app/main.py` — Lifespan integration
- `app/api/v1/endpoints/actuators.py` — Test endpoint
- `web-dashboard/src/i18n.ts` — Localization
- `web-dashboard/src/App.tsx` — StreamViewerPage component
- `web-dashboard/package.json` — `hls.js` dependency

## Verification Checklist
- [ ] API starts without errors (`/health` returns 200)
- [ ] Actuator test endpoint returns real status with `method` field
- [ ] Offline actuator triggers Telegram alert after 3 min
- [ ] IP rediscovery works when DHCP lease changes
- [ ] Dashboard language selector switches EN/RU/ES
- [ ] Camera stream opens in new window with HLS playback