# Oxrana map: real health + WS alarm geofence

## Backend facts (verified this session)
- `GET /api/v1/sites/{id}/equipment/health` returns:
  ```json
  { "site_id": "...", "total": N, "online": M, "offline": N-M,
    "devices": [ { "device_type": "camera|actuator|detector",
                    "name": "...", "is_online": bool, "last_seen": "ISO|null" } ] }
  ```
  Cameras/actuators `is_online` is written by the 60s `CameraHealthMonitor` /
  `ActuatorHealthMonitor` (lifespan, main.py). Detectors have NO health column;
  proxy = `is_enabled AND any(camera.is_online)` on the site.
- `POST /api/v1/sites/{id}/equipment/test` runs a REAL probe (CameraDiscovery +
  ActuatorClient.test_connection), writes is_online/last_seen, returns summary.
  Verified: HTTP 200, 4/4 online on a live test.
- `POST /api/v1/sites/{id}/cameras|actuators|detectors` create equipment.
  Cameras route is `/sites/{id}/cameras` (NOT `/cameras`). Verified HTTP 201.

## Frontend pattern (Oxrana.tsx)
- Load health per site on mount + `setInterval(loadHealth, 30000)`.
- Yellow alarm pin when `equipment_online < equipment_total` (real offline gear).
- Red pin on `alarm.triggered` from WS (not from the 30s poll).
- Detail modal opens on pin/row click: equipment list (is_online from health) +
  recent alarms (filter `alarms` by `site_id`) + "Проверить" button ->
  `apiClient.testSiteEquipment(siteId)` then refresh health.

## WebSocket (instant geofence)
Open one socket per visible site inside the `Oxrana` component (not in `SiteMap`):
```ts
const ws = new WebSocket(`ws://${host}:3001/api/v1/ws/${siteId}?token=${token}`);
ws.onmessage = (e) => {
  const msg = JSON.parse(e.data);
  if (msg.type === 'alarm.triggered') {
    setSites(prev => prev.map(s => s.id === siteId
      ? { ...s, active_alarms: (s.active_alarms||0) + 1 } : s));
  }
};
ws.onclose = () => setTimeout(() => reconnect(siteId), 3000); // backoff
```
Token: reuse the same JWT the REST client holds (see `api.ts` auth module).
The server requires `?token=` or closes with 4401.

## Build note
`npm run build` = `tsc -b && vite build`. `tsc -b` (composite) can false-positive
`TS2304` when a symbol lives in a sibling component (`SiteMap`) but is used in
`Oxrana`. Declare the state (`selectedSite`) inside the component that uses it.
`npx tsc --noEmit` and bare `vite build` both pass; only `tsc -b` errors.
