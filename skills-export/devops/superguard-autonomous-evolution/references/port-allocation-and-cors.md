# SuperGuard Port Allocation & CORS Reference

## Port Allocation (Locked: 3000-3010)

| Port | Service | Protocol | Purpose |
|------|---------|----------|---------|
| **3000** | Dashboard (Frontend) | TCP/HTTP | React/Flutter/Vite frontend via `serve -s dist` |
| **3001** | API Server (Backend) | TCP/HTTP + WS | FastAPI + Uvicorn + WebSocket + Health Monitor + Telegram Bot |
| 3002-3010 | Reserved | — | Future services |

**PXNode (DO NOT TOUCH):**
| Port | Service |
|------|---------|
| 8080 | PXNode API Server |
| 8000 | PXNode Dashboard/ICE Hidden Service |
| 9050/9051 | Tor SOCKS/Control |
| 10808 | Xray SOCKS |
| 17225 | SimpleX Bridge WS |

## CORS Configuration (config.py)

```python
cors_origins: List[str] = Field(
    default=[
        "http://localhost:3000", "http://127.0.0.1:3000",  # Dashboard
        "http://localhost:3001", "http://127.0.0.1:3001",  # API (for direct calls)
        "http://localhost:5173", "http://127.0.0.1:5173"   # Vite dev
    ]
)
```

**Must include both 3000 and 3001** because:
- Dashboard (3000) makes API calls to 3001
- Direct API testing from browser also uses 3001

## Systemd Services

```ini
# /etc/systemd/system/superguard-api.service
ExecStart=/usr/bin/python3 -m uvicorn app.main:app --host 0.0.0.0 --port 3001

# /etc/systemd/system/superguard-dashboard.service  
ExecStart=/home/thomas/.local/bin/npx serve -s dist -l 3000
```

## Frontend Hardcoded Port Fixes

Files updated from 8080/8000/8001 → 3001:
- `superguard-dashboard/src/api/api.ts` — API_BASE
- `superguard-dashboard/src/hooks/useWebSocket.ts` — WS URLs
- `superguard-dashboard/src/pages/Notifiers.tsx` — Signal placeholder
- `superguard-dashboard/src/pages/CameraBindings.tsx` — fetch URLs
- `superguard-dashboard/src/pages/System.tsx` — API/WebSocket display

## Health Monitor

- **Interval**: 60 seconds
- **Checks**: Ping → Tuya protocol → ARP/MAC rediscovery
- **Alert threshold**: 3 consecutive failures (3 min) → Telegram
- **Auto-repair**: Frontend repair every 2 min via MAC/ARP

## Actuator Config Format

```json
{
  "mac": "d8:c8:0c:d6:45:6c",
  "ip": "192.168.1.129",      // FLAT string, NOT nested {"ip": "..."}
  "device_id": "bfd23bfc0bdd93b6904c3s",
  "local_key": "m+<ri=H[/r9./v;w",
  "version": 3.4,
  "port": 6668
}
```

**Bug**: Config update endpoint was accepting nested `{"ip": {"ip": "..."}}` — broke health monitor. Fixed by validating flat structure.

## WebSocket Endpoints

| Event | Endpoint |
|-------|----------|
| Alarms | `ws://localhost:3001/ws/{siteId}` |
| Cameras | `ws://localhost:3001/ws/{siteId}` |
| Actuators | `ws://localhost:3001/ws/{siteId}` |
| Detection | `ws://localhost:3001/ws/{siteId}` |
| System | `ws://localhost:3001/ws/system` |

## 24/7 Operation

- **Restart only via sudo**: `sudo systemctl restart superguard-api superguard-dashboard`
- **Logs via sudo**: `sudo journalctl -u superguard-api -f`
- **Auto-start on boot**: `systemctl enable superguard-api superguard-dashboard`
- **Port conflict resolution**: Kill old processes before restart: `lsof -ti:3001 | xargs kill -9`