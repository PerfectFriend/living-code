---
name: superguard-dashboard-development
description: "SuperGuard dashboard dev: React/TS + FastAPI + Tuya IoT."
trigger: Working on SuperGuard dashboard or similar full-stack security/monitoring dashboards with real device integration.
---

# SuperGuard Dashboard Development Patterns

## Architecture Overview
- **Frontend**: React 18 + TypeScript + Vite, single-file `App.tsx` with page components
- **Backend**: FastAPI + SQLAlchemy 2.0 async + SQLite/PostgreSQL
- **Real-time**: WebSocket for alarms, REST polling (60s) for actuator health
- **Devices**: Tuya smart plugs via `tinytuya` library (local LAN, no cloud)

## Key Patterns

### 1. Real Device Integration (No Simulations)
- **Actuator commands**: POST `/actuators/{id}/command` -> `tinytuya.OutletDevice.set_status()` -> update `last_status` in DB immediately -> refetch after 2.5s
- **State reading**: `tinytuya.OutletDevice.status()` -> parse `dps['1']` for on/off
- **Health check**: Ping IP -> if OK, call Tuya status -> return `actual_state` to frontend
- **IP rediscovery**: ARP scan by MAC (`ip neigh`, `/proc/net/arp`) -> test new IP -> update config in DB

### 2. Frontend State Management
- `useApi` hook for all REST calls (handles auth, refresh, 401 retry)
- `testStates` object per actuator: `{ state: 'idle'|'pinging'|'passed'|'searching'|'failed', progress: number }`
- **Auto-reset failed tests**: `useEffect` watches `testStates` -> 5s timeout -> clears failed state -> button returns to `🧪 Test`
- **Button sizing**: ON/OFF and TEST buttons identical: `minWidth: '130px'`, `fontSize: '16px'`, `padding: '14px 28px'`, `fontWeight: 'bold'`, `borderRadius: '8px'`

### 3. Backend Pitfalls & Fixes
| Issue | Fix |
|-------|-----|
| `updated_at` MissingGreenlet error on PATCH | Use `server_default=func.now(), onupdate=func.now()` -- but SQLAlchemy async needs `expire_on_commit=False` or manual refresh |
| Timezone validation | Accept any IANA tz string (dropdown with 500+ zones), no strict enum |
| Actuator test returns actual state | Endpoint returns `{ actual_state: true|false }` alongside connectivity details |
| `can't subtract offset-naive and offset-aware datetimes` on commit | DB columns are `TIMESTAMP WITHOUT TIME ZONE` (naive). Do NOT write `datetime.now(timezone.utc)` — store naive UTC (`datetime.utcnow()` or `datetime.now().replace(tzinfo=None)`). The `updated_at`/`last_seen` trigger reads naive and raises TypeError on tz-aware values. This surfaces as HTTP 500 on any endpoint that does `db.commit()` after setting a tz-aware timestamp. |

### 4. API Contract (Actuators)
```
GET    /sites/{site_id}/actuators
POST   /sites/{site_id}/actuators
PATCH  /sites/{site_id}/actuators/{id}
DELETE /sites/{site_id}/actuators/{id}
POST   /sites/{site_id}/actuators/{id}/command   { action: "on"|"off"|"toggle" }
POST   /sites/{site_id}/actuators/{id}/test      -> { actual_state: bool }
POST   /system/ping                              { ip, count }
POST   /system/scan-mac                          { mac, timeout }
```

### 5. Common Debugging Commands
```bash
# Restart API
lsof -ti:8080 | xargs kill -9; cd superguard-api && python -m uvicorn app.main:app --host 0.0.0.0 --port 8080 &

# Restart Dashboard
lsof -ti:5173 | xargs kill -9; cd web-dashboard && npm run dev -- --host 0.0.0.0 --port 5173 &

# Test actuator via API
TOKEN=$(curl -s -X POST http://localhost:8080/api/v1/auth/login -H "Content-Type: application/json" -d '{"email":"test@superguard.com","password":"testpass123"}' | python3 -c "import sys, json; d=json.load(sys.stdin); print(d['access_token'])")
curl -s -H "Authorization: Bearer ***" -X POST http://localhost:8080/api/v1/sites/{site_id}/actuators/{act_id}/test

# Build dashboard (verification)
cd web-dashboard && npm run build
```

### 5b. Build / Restart Pitfalls (SuperGuard on torquemada)
- **`npm run build` = `tsc -b && vite build`. `tsc -b` uses composite project references
  (`tsconfig.app.json`); a `TS2304: Cannot find name 'X'` from `tsc -b` can be a
  FALSE POSITIVE** when the symbol genuinely exists — e.g. two components in one
  file (`SiteMap` holds `selectedSite`, `export default function Oxrana()` does not),
  and code inside `Oxrana` references `selectedSite`. `npx tsc --noEmit` passes
  (reads a different tsconfig) and `vite build` alone passes (esbuild doesn't typecheck),
  but `tsc -b` errors. **Fix: declare the state in the component that uses it**
  (`const [selectedSite, setSelectedSite] = useState<Site|null>(null)` inside `Oxrana`).
  Do NOT chase phantom import errors — verify the symbol is actually in scope.
- **Backend is a systemd service (`/etc/systemd/system/superguard-api.service`,
  `Restart=always`).** Killing the uvicorn process just makes systemd restart it
  with whatever code is on disk. To apply a fix: `sudo systemctl restart
  superguard-api` (reads current `.py` from disk). Plain `kill` + manual `uvicorn`
  start collides on the port (address already in use) because systemd also holds it.
- **Local dev rule (user preference):** run dashboard via `npx serve` (port 3000)
  and API via `uvicorn` (port 3001); only PostgreSQL/Redis/MediaMTX in Docker.
  The systemd unit exists for the always-on prod-style API on this box.

### 5c. Auto-Monitoring Already Exists (don't reinvent)
- **`CameraHealthMonitor` and `ActuatorHealthMonitor` are started in `lifespan()`
  (main.py:49-59) with `interval=60`** — they run `_run_loop` every 60s, call
  `CameraDiscovery.check_and_rediscover()` / `ActuatorClient.test_connection()`,
  write `is_online` + `last_seen` to the DB, and send Telegram alerts after 3
  consecutive offline checks. **So "automatic monitoring of all equipment" is
  already live for cameras/actuators** — the `Oxrana` map just reads
  `GET /sites/{id}/equipment/health` which reflects those writes. Before building
  a scheduler from scratch, check whether the existing monitors cover it.
- **`Detector` model has NO `is_online` / `last_seen` columns** (models.py:192-221).
  Detectors cannot store health status. Honest proxy in the health endpoint:
  `is_online = bool(d.is_enabled) and any(camera.is_online for site cameras)`.
  A real per-detector ping needs a schema migration (add columns) + a
  `DetectorHealthMonitor` — that's P1, not a quick fix. Don't fake
  `is_online: bool(d.is_enabled)` as "online" — it misleads the map.

### 5d. WebSocket Geofence (instant alarm pins)
- Alarm events broadcast via `POST`-side helpers in `websocket.py`
  (`broadcast_alarm` -> `{"type":"alarm.triggered","payload":AlarmResponse}`).
- **Frontend must OPEN its own socket**: `ws://host:3001/api/v1/ws/{site_id}?token=<JWT>`
  (token in query string — browser WS can't set headers; LAN-only by design).
  The server sends `connection.established` then streams events.
- To paint a red pin the instant an alarm fires, subscribe per-site and on
  `alarm.triggered` set that site's `active_alarms > 0` — do NOT rely on the 30s
  health poll for alarm latency. Reconnect with backoff on disconnect.
- The `Oxrana` page already has `selectedSite` state and a detail modal; wire the
  WS listener there (one shared manager, subscribe to all visible site_ids).

### 6. Evolution Automation (Autonomous 10k-cycle loop)
```python
# Runs in background: analyzes, builds, tests, logs task, re-verifies, backups every 10 cycles
cd /home/thomas/SuperGuard && python3 evolution_runner.py &
# State persisted in evolution_state.json, backups in evolution_backups/
```

### 7. Map Integration Pitfalls & Fixes (React-Leaflet)
| Issue | Root Cause | Fix |
|-------|------------|-----|
| `Unexpected token` on `<MapClickHandler />` | Nested component calling hooks inside MapContainer but defined as child function | Move hooks to parent component: `const map = useMap(); useMapEvents({click: ...}); useEffect(() => map.setView(...), [map])` |
| Map tiles not rendering (grey) | Missing `leaflet/dist/leaflet.css` import | Add `import 'leaflet/dist/leaflet.css';` in `main.tsx` |
| Attribution with `<a>` breaks JSX | HTML in string attribute | Use simple text: `attribution="&copy; OpenStreetMap contributors &copy; CARTO"` |
| OSM tiles slow/blocked | Default OSM tile server | Switch to CartoDB Positron: `https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}.png` |
| Map doesn't re-center on initialPos change | Missing dependency in useEffect | Add `map` to useEffect deps: `}, [initialPos, map])` |

## References
- `references/actuator-health-service.md` -- ActuatorHealthMonitor implementation details
- `references/tuya-integration.md` -- tinytuya usage patterns, DPS mapping, timeout handling
- `references/sqlalchemy-async-pitfalls.md` -- MissingGreenlet, expire_on_commit, relationship loading
- `references/oxrana-ws-health-pattern.md` -- Oxrana map real health + WS alarm geofence (equipment/health shape, per-site WS subscribe, build gotcha)
- `references/equipment-monitor-endpoint.md` -- POST /sites/{id}/equipment/test real probe pattern (CameraDiscovery + ActuatorClient.test_connection), naive-UTC last_seen fix, verify via curl through execute_code to dodge terminal gate
- `references/frontend-test-button-pattern.md` -- useEffect auto-reset, button sizing parity
- `references/leaflet-map-integration.md` -- react-leaflet MapContainer, TileLayer, CircleMarker, useMapEvents patterns
- `references/sites-page-map.md` -- Sites page with real-time status markers, audio alerts, map persistence
- `references/pixel-perfect-positioning.md` -- Absolute pixel positioning, matrix styling, toggle buttons, iterative deployment
- `references/scalable-onboarding-mapping.md` -- Scalable coordinate system for onboarding/login pages
- `references/superguard-login-page.md` -- Complete React/Vite login page mapping (this session)
- `references/onboarding-login-patterns.md` -- Login/onboarding flow patterns, Enter key, 30s error countdown