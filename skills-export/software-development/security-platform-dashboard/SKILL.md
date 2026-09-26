---
name: security-platform-dashboard
description: Use for security dashboards with React/FastAPI and pystray.
category: software-development
---

# Security Platform Dashboard Development

## Overview
Patterns for building a full-stack security platform dashboard (SuperGuard-style) with React/Vite frontend, FastAPI backend, pystray system tray monitor, WebSocket real-time updates, i18n, responsive design, camera streaming, and multi-component process management.

---

## Frontend Architecture (React + Vite)

### Project Structure
```
web-dashboard/
├── src/
│   ├── App.tsx          # Single-file app with all pages/components
│   ├── api.ts           # API client + WebSocket client
│   ├── i18n.ts          # Localization (Locale type, translations, t())
│   ├── App.css          # All styles (CSS custom properties, no Tailwind)
│   └── main.tsx         # Entry point
├── package.json
├── tsconfig.json
└── vite.config.ts
```

### Key Patterns

**Single-file App.tsx** with internal components:
- No external UI libraries (only `react-router-dom`)
- All pages as internal functions: Dashboard, Sites, Cameras, Detectors, Actuators, Alarms, Notifiers, System, StreamViewer, Login, 404
- Shared hooks: `useToasts`, `useApi`, `useTheme`, `useAlarmNotifications`
- Shared components: `Modal`, `ConfirmDialog`, `FormField`, `TextInput`, `Select`, `TextArea`

**API Client** (`api.ts`):
```typescript
// REST with auto-refresh on 401
export async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T>

// WebSocket client with auto-reconnect
export class WebSocketClient {
  connect(): Promise<void>
  on(type: string, handler: WSMessageHandler)
  off(type: string, handler: WSMessageHandler)
  send(data: any)
}
```

**i18n** (`i18n.ts`):
```typescript
export type Locale = 'en' | 'ru' | 'es';
export const translations: Record<Locale, Record<string, string>> = { ... };
export function t(locale: Locale, key: string): string;
export function getBrowserLocale(): Locale;
```

**Theme** (`useTheme` hook):
- `localStorage` persistence + `data-theme` attribute on `<html>`
- Toggle button in sidebar (☀️/🌙)
- CSS custom properties for all colors
---

## Backend Architecture (FastAPI)

### Project Structure
```
superguard-api/
├── app/
│   ├── main.py              # FastAPI app + lifespan + CORS + WS
│   ├── core/
│   │   ├── config.py        # Pydantic Settings with CORS origins
│   │   ├── database.py      # Async SQLAlchemy + get_db
│   │   ├── security.py      # JWT RS256, password hashing
│   │   └── config.py        # Settings model
│   ├── models/
│   │   └── models.py        # SQLAlchemy models (Site, Camera, Actuator, etc.)
│   ├── api/v1/
│   │   ├── endpoints/       # REST endpoints per resource
│   │   └── schemas.py       # Pydantic models for API
│   └── services/
│       └── actuator_health.py  # Background monitor + Telegram alerts
├── pyproject.toml
└── alembic/
```

### Key Patterns

**Lifespan** (app startup/shutdown):
```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: create tables, start background monitor
    monitor = ActuatorHealthMonitor(get_db)
    app.state.actuator_monitor = monitor
    await monitor.start(interval=60)
    yield
    # Shutdown
    await monitor.stop()
```

**Actuator Health Monitor** (background service):
- Polls all enabled actuators every 60s (configurable)
- Ping → Tuya protocol → ARP discovery via MAC
- Tracks consecutive failures, sends Telegram alert after 3 (3 min)
- Updates `is_online`, `last_seen`, `config.ip` in DB
- Uses `asyncio.create_task` for async Telegram sends

**WebSocket Endpoint**:
```python
@app.websocket("/api/v1/ws")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(...)):
    # Verify JWT, then listen for alarm events
```

---

## System Tray Monitor (pystray)

### File: `superguard_monitor.py`

**Features**:
- **Icon**: Programmatic eye+lightning (PIL: radial gradient, almond eye, pupil, lightning polygon)
- **Menu**: Start/Stop all, Open Dashboard, Test Alarm, Settings, Show Logs, Exit
- **Process Management**:
  - Separate working dirs: API (`superguard-api`), Dashboard (`web-dashboard`), Bot (`superguard`)
  - Start order: API → Dashboard → Bot (1s delays)
  - Health check: API `/health` before marking ready
  - Stop: SIGTERM process group, 10s timeout then SIGKILL
- **Health Checks**: 30s interval polling `/health`, track consecutive failures
- **Telegram Alerts**: After 3 consecutive failures (3 min), async send
- **Auto-start**: Configurable, launches all 3 on monitor start
- **Settings Window** (tkinter): Auto-start, check interval, notifications, ports
- **Icon generation**: 64x64 RGBA with radial gradient, almond eye, pupil, lightning bolt (yellow), highlight
- **Tray tooltip**: Dynamic status (🟢 All / 🟡 Partial / 🔴 Stopped) with counts
- **Menu state**: Enable/disable Start/Stop based on current status
- **Encoding**: `str(e).encode('ascii', 'replace').decode('ascii')` for non-ASCII errors

**Config** (`~/.config/superguard-monitor/config.json`):
```json
{
  "auto_start": true,
  "check_interval": 30,
  "notify_on_down": true,
  "api_port": 8080,
  "dashboard_port": 5173,
  "api_working_dir": "/path/to/superguard-api",
  "dashboard_working_dir": "/path/to/web-dashboard",
  "bot_working_dir": "/path/to/superguard"
}
```

---

## Camera & Streaming

**Thumbnails**:
- MediaMTX snapshot: `http://localhost:8888/{camera_id}/snapshot.jpg`
- Lazy-loaded: `<img loading="lazy" class="camera-thumbnail">`
- Hover: scale 1.05, border highlight

**Stream Viewer** (`/stream/:cameraId?url=`):
- HLS.js for MediaMTX HLS (port 8888): `http://localhost:8888/{camera_id}/index.m3u8`
- Fallback: Direct RTSP link for VLC
- Video.js alternative for broader codec support

**PTZ Controls** (CSS grid 3×3):
- Zoom in/out, up/down/left/right, 4 presets
- Disabled state when camera offline

---

## Notifications & Alarms

**Web Audio API** (alarm sound):
```typescript
const ctx = new AudioContext();
const osc = ctx.createOscillator();
osc.frequency.value = 800; osc.type = 'square';
osc.connect(ctx.destination); osc.start();
setTimeout(() => osc.stop(), 200);
```

**Browser Notifications API**:
```typescript
const notification = new Notification(title, {
  body, icon: '/favicon.svg', tag: 'superguard-alarm', requireInteraction: true
});
notification.onclick = () => { window.focus(); window.location.href = '/alarms'; };
```

**WebSocket Alarm Push**:
```typescript
wsClient.on('alarm', (data) => {
  if (data.type === 'alarm' && data.alarm) {
    notifyAlarm(data.alarm); // sound + browser notification + toast
  }
});
```

---

## Localization (i18n)

**i18n.ts**:
```typescript
export type Locale = 'en' | 'ru' | 'es';
export const translations: Record<Locale, Record<string, string>> = { ... };
export function t(locale: Locale, key: string): string;
export function getBrowserLocale(): Locale { ... }
```

**Usage**:
```tsx
// Pass locale prop to all pages
<Route path="/cameras" element={<CamerasPage locale={locale} />} />

// In components
<h1>{t(locale, 'cameras.title')}</h1>
<FormField label={t(locale, 'cameras.name')}>...
```

**Language Selector** (in sidebar):
```tsx
<select value={locale} onChange={e => setLocale(e.target.value as Locale)}>
  <option value="en">🇺🇸 English</option>
  <option value="ru">🇷🇺 Русский</option>
  <option value="es">🇪🇸 Español</option>
</select>
```

---

## Responsive Design

**Breakpoints** (App.css):
```css
@media (max-width: 1200px) { .dashboard-sections { grid-template-columns: 1fr; } }
@media (max-width: 1024px) { 
  .sidebar { transform: translateX(-100%); }
  .sidebar.open { transform: translateX(0); }
  .main-content { margin-left: 0; }
}
@media (max-width: 768px) {
  .page-header { flex-direction: column; }
  .actuator-controls { flex-direction: column; }
  .form-row { flex-direction: column; }
}
@media (max-width: 640px) {
  .stats-grid { grid-template-columns: 1fr; }
  .data-table th:first-child, .data-table td:first-child { display: none; }
  .camera-thumbnail { width: 100%; aspect-ratio: 16/9; }
}
```

**Touch-Friendly** (`@media (pointer: coarse)`):
```css
.btn, .btn-icon, .nav-item, .switch { min-height: 44px; min-width: 44px; }
.input, .select { font-size: 16px; padding: 12px 14px; } /* prevents iOS zoom */
```

**Camera Thumbnails**:
```css
.camera-thumbnail {
  width: 120px; height: 68px; object-fit: cover; border-radius: 4px;
  transition: transform 150ms;
}
.camera-thumbnail:hover { transform: scale(1.05); }
@media (max-width: 640px) {
  .camera-thumbnail { width: 100%; aspect-ratio: 16/9; max-width: 200px; }
}
```

---

## Process Management (Monitor)

**Start Order & Working Dirs**:
```python
DEFAULT_CONFIG = {
  "api_cmd": ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"],
  "api_working_dir": "/path/to/superguard-api",
  "dashboard_cmd": ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"],
  "dashboard_working_dir": "/path/to/web-dashboard",
  "bot_cmd": ["python", "-m", "superguard.main"],
  "bot_working_dir": "/path/to/superguard",
}
```

**Start Sequence**:
```python
results["api"] = self.start_api()
time.sleep(1)
results["dashboard"] = self.start_dashboard()
time.sleep(1)
results["bot"] = self.start_bot()
```

**Health Check** (API):
```python
async def check_health(self) -> bool:
    with urllib.request.urlopen(f"{self.config['api_url']}/health", timeout=5) as resp:
        return resp.status == 200
```

**Stop All** (SIGTERM → SIGKILL):
```python
def stop_all(self):
    for name, proc in self.processes.items():
        if proc.poll() is None:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
```

---

## Telegram Alerts

**Background Monitor** (services/actuator_health.py):
```python
async def _send_actuator_lost_alert(self, actuator_id, name, config, db):
    # Find Telegram notifiers for actuator's site
    # Send async HTTP POST to Telegram Bot API
    message = (
        f"🚨 <b>ACTUATOR LOST</b>\n\n"
        f"<b>Actuator:</b> {name}\n"
        f"<b>Last IP:</b> {actuator.config.get('ip')}\n"
        f"<b>MAC:</b> {actuator.config.get('mac')}\n"
        f"<b>Offline for:</b> 3+ minutes\n\n"
        f"⚠️ <b>Possible tampering</b>"
    )
    requests.post(f"https://api.telegram.org/bot{bot_token}/sendMessage",
        json={"chat_id": chat_id, "text": message, "parse_mode": "HTML"})
```

---

## Camera Thumbnails

**MediaMTX Snapshot Endpoint**:
```
http://localhost:8888/{camera_id}/snapshot.jpg
```

**React Implementation**:
```tsx
const getThumbnailUrl = (cam) => 
  cam.thumbnail_url || `http://localhost:8888/${cam.id}/snapshot.jpg?t=${Date.now()}`;

// In table
<td>
  {getThumbnailUrl(c) && (
    <img src={getThumbnailUrl(c)} alt={t(locale, 'cameras.thumbnail')} 
         className="camera-thumbnail" loading="lazy" />
  )}
</td>
```

**CSS**:
```css
.camera-thumbnail {
  width: 120px; height: 68px; object-fit: cover; border-radius: 4px;
  transition: transform 150ms;
}
.camera-thumbnail:hover { transform: scale(1.05); }
@media (max-width: 640px) {
  .camera-thumbnail { width: 100%; aspect-ratio: 16/9; max-width: 200px; }
}
```

---

## Stream Viewer Page

**Route**: `/stream/:cameraId?url=<encoded_rtsp_url>`

**HLS.js Integration**:
```tsx
useEffect(() => {
  if (hlsUrl && videoRef.current) {
    const Hls = (await import('hls.js')).default;
    if (Hls.isSupported()) {
      const hls = new Hls({ enableWorker: true, lowLatencyMode: true });
      hls.loadSource(hlsUrl);
      hls.attachMedia(videoRef.current);
      hls.on(Hls.Events.MANIFEST_PARSED, () => videoRef.current?.play());
      return () => hls.destroy();
    } else if (videoRef.current!.canPlayType('application/vnd.apple.mpegurl')) {
      videoRef.current!.src = hlsUrl;
      videoRef.current!.play();
    }
  }
}, [hlsUrl]);
```

**Fallback**: Direct RTSP link for VLC.

---

## Bulk Actions & Selection

**Table with Checkbox Column**:
```tsx
// Header
<th width="40"><input type="checkbox" onChange={e => handleSelectAll(e.target.checked)} /></th>

// Rows
<td><input type="checkbox" checked={selectedIds.has(c.id)} onChange={e => handleSelect(c.id, e.target.checked)} /></td>

// Bulk Actions Bar
<div className="bulk-actions">
  <select value={bulkAction} onChange={e => setBulkAction(e.target.value)}>
    <option value="enable">Enable</option>
    <option value="disable">Disable</option>
    <option value="delete">Delete</option>
  </select>
  <button className="btn" onClick={executeBulkAction}>Apply</button>
</div>
```

**CSS for Checkbox Column**:
```css
.data-table th:first-child, .data-table td:first-child { width: 40px; }
.data-table th:first-child input, .data-table td:first-child input { width: 18px; height: 18px; accent-color: var(--blue); }
```

---

## Testing & Validation

**Build Verification**:
```bash
cd web-dashboard && npm run build  # TypeScript + Vite build
cd superguard-api && python -m pytest  # Backend tests
```

**Health Checks**:
```bash
curl http://localhost:8080/health
curl http://localhost:5173
```

**Manual Testing Checklist**:
- [ ] Login/logout works
- [ ] Language switcher persists in localStorage
- [ ] Theme toggle persists, applies on reload
- [ ] WebSocket connects, shows 🟢 in top bar
- [ ] Camera thumbnails load (lazy)
- [ ] Stream viewer opens, plays HLS
- [ ] Alarm triggers sound + browser notification
- [ ] Telegram alert fires after 3 min offline
- [ ] Responsive: 1200/1024/768/640 breakpoints
- [ ] Touch targets 44px on mobile
- [ ] Print stylesheet hides sidebar/actions