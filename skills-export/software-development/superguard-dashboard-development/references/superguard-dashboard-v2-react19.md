# SuperGuard Dashboard v2 — React 19 + Radix UI + Tailwind

**Location**: `/home/thomas/SuperGuard/superguard-dashboard/`  
**Built**: `dist/` exists (Vite production build)  
**Stack**: React 19 + TypeScript + Vite 8 + Radix UI + Tailwind 3.4 + i18next + HLS.js

## Key Differences from v1 (web-dashboard)

| Aspect | v1 (web-dashboard) | v2 (superguard-dashboard) |
|--------|-------------------|--------------------------|
| React | 18 | **19** |
| UI Kit | Custom CSS-in-JS | **Radix UI primitives** (40+ components) |
| Styling | Custom | **Tailwind CSS** + tailwind-merge |
| i18n | None | **react-i18next** (namespaces) |
| State | useApi hook + local | **useApiData hooks** + WebSocket |
| Routing | Manual | **react-router-dom v6** (lazy pages) |
| Video | video.js | **HLS.js** (hls.js imported) |
| Auth | Basic | Full login/register/refresh + JWT |
| Push | None | **Browser Push API** + Sonner toasts |

## Architecture

### Pages (lazy-loaded)
```
/                          → Dashboard.tsx (main overview)
/oxrana                    → Oxrana.tsx (guard view)
/sites                     → Sites.tsx
/cameras                   → Cameras.tsx
/sites/:id/cameras/:id     → CameraDetail.tsx
/sites/:id/detectors       → Detectors.tsx
/sites/:id/actuators       → Actuators.tsx
/sites/:id/alarms          → Alarms.tsx
/sites/:id/notifiers       → Notifiers.tsx
/system                    → System.tsx (logs, backup, ping, MAC scan)
```

### Data Hooks (`useApiData.ts`)
- `useSites()`, `useSite(siteId)`, `useSiteDashboard(siteId)`
- `useCameras(siteId)`, `useActuators(siteId)`, `useDetectors(siteId)`
- `useAlarms(siteId)`, `useNotifiers(siteId)`
- `useSystemHealth()` — polls `/system/health` every 30s
- `useSystemLogs({level, limit})`, `useSystemVersion()`, `useAuth()`
- `useDetection()` — manual trigger/cancel/state

### API Service (`api.ts`)
Base URL: `import.meta.env.VITE_API_URL || 'http://localhost:8080/api/v1'`
- Axios instance with JWT auto-refresh (401 → refresh token → retry)
- Full typed endpoints for all entities
- File upload for backup restore (`multipart/form-data`)

### Real-time
```tsx
// System health WebSocket
const { connected } = useWebSocket('ws://localhost:8080/ws/system', new Map([
  ['health', () => refetchHealth()],
  ['log', () => {}],
]));

// Alarms WebSocket
const { connected } = useWebSocket('ws://localhost:8080/ws/alarms/all', new Map([
  ['alarm', () => refetchAlarms()],
  ['alarm_ack', () => refetchAlarms()],
  ['alarm_resolve', () => refetchAlarms()],
]));
```

### Push Notifications
```tsx
const { showAlarmNotification, requestPermission, permission } = usePushNotifications();

// Auto-request on load
useEffect(() => {
  if (!notifRequested && permission === 'default') {
    requestPermission();
    setNotifRequested(true);
  }
}, [permission, requestPermission]);

// On new triggered alarm
useEffect(() => {
  const newTriggered = alarms.filter(a => a.state === 'triggered' && !prevAlarms.some(p => p.id === a.id));
  newTriggered.forEach(alarm => showAlarmNotification({...}));
  setPrevAlarms(alarms);
}, [alarms]);
```

## Build & Serve

```bash
# Dev
cd /home/thomas/SuperGuard/superguard-dashboard && npm run dev

# Build (outputs to dist/)
npm run build

# Preview built
npx vite preview --port 3000

# Nginx static serve
# server { root /home/thomas/SuperGuard/superguard-dashboard/dist; try_files $uri /index.html; }
```

## Missing / TODO (as of 2026-08-20)
- [ ] WebSocket backend handlers (`/ws/system`, `/ws/alarms/all`)
- [ ] Auth pages (Login.tsx, Register.tsx) — hooks exist, no UI
- [ ] Camera video player component (HLS.js ready, no component)
- [ ] Map/Leaflet integration (installed, not used)
- [ ] CameraBindings page — route exists, minimal UI
- [ ] Rules page — route exists, minimal UI

## Migration Notes (v1 → v2)
- API types expanded: `SystemHealth`, `SystemLog`, `DashboardResponse`, `Notifier`, `ActuatorCommand`, `DetectorCreate/Update`
- `useSites` now returns `camera_count`, `actuator_count`, `detector_count`, `active_alarms` per site
- `SystemHealth` includes `cameras_online`, `cameras_total`, `active_alarms`, `uptime_seconds`
- Alarm state machine: `triggered` → `acknowledged` → `resolved` / `silenced`
- Notifier types: `telegram` | `email` | `sms` | `pushover` | `webhook` | `mqtt` | `signal`