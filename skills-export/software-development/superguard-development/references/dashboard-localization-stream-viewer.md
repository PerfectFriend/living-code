# Dashboard Localization + Stream Viewer Patterns

## Localization (i18n) Implementation

### Architecture
- `src/i18n.ts` — centralized translations for EN/RU/ES
- `useLocale` hook in App.tsx with localStorage persistence
- Language selector in sidebar footer
- All UI strings use `t(locale, 'key')` function

### Translation Structure
```typescript
type Locale = 'en' | 'ru' | 'es';

export const translations: Record<Locale, Record<string, string>> = {
  en: { 'nav.dashboard': 'Dashboard', 'nav.cameras': 'Cameras', ... },
  ru: { 'nav.dashboard': 'Панель', 'nav.cameras': 'Камеры', ... },
  es: { 'nav.dashboard': 'Panel', 'nav.cameras': 'Cámaras', ... },
};
```

### Adding New Languages
1. Add locale to `type Locale`
2. Add complete translation object to `translations`
3. Update `getBrowserLocale()` detection
4. Add option to language selector in App.tsx sidebar

### Key Integration Points
- App.tsx: `const [locale, setLocale] = useState<Locale>(() => saved || getBrowserLocale())`
- Persistence: `useEffect(() => localStorage.setItem('locale', locale), [locale])`
- Pass locale to all page components via Router props
- All components receive `locale` prop and use `t(locale, 'key')`

## Stream Viewer (Camera Stream Playback)

### Route Setup
```tsx
// In App.tsx Routes
<Route path="/stream/:cameraId" element={<StreamViewerPage />} />
```

### StreamViewerPage Component
- Opens in new window: `window.open(viewUrl, \`cam-\${cam.id}\`, 'width=800,height=600')`
- Receives RTSP URL via query param: `/stream/:cameraId?url=encoded_rtsp_url`
- Constructs HLS URL: `http://localhost:8888/${cameraId}/index.m3u8` (MediaMTX HLS endpoint)

### HLS Playback with hls.js
```typescript
// Dynamic import for HLS support
const Hls = (await import('hls.js')).default;
if (Hls.isSupported()) {
  const hls = new Hls({ enableWorker: true, lowLatencyMode: true });
  hls.loadSource(hlsUrl);
  hls.attachMedia(videoRef.current);
  hls.on(Hls.Events.MANIFEST_PARSED, () => videoRef.current?.play());
  return () => hls.destroy();
} else if (videoRef.current!.canPlayType('application/vnd.apple.mpegurl')) {
  // Safari native HLS
  videoRef.current!.src = hlsUrl;
}
```

### Fallback Strategy
1. **Primary**: HLS via MediaMTX (port 8888) - lowest latency, browser-native
2. **Fallback**: Direct RTSP link for VLC/external player
3. **Info panel**: Shows both URLs for debugging

### Dependencies Added
```json
"hls.js": "^1.5.17",
"video.js": "^8.16.1",  // optional, for video-js wrapper
"videojs-contrib-hls": "^5.15.0"
```

## Database Entity Updates

### Adding Pre-configured Entities
```python
# Camera with Zone
cam = Camera(site_id=..., name=..., stream_url=..., zone_rows=3, zone_cols=3, zone_cell=5)
db.add(cam)
await db.flush()
zone = Zone(camera_id=cam.id, rows=3, cols=3, cell=5)
db.add(zone)
await db.commit()

# Actuator (Tuya)
act = Actuator(site_id=..., name='plug1', type=ActuatorType.tuya, config={...})
db.add(act)

# Detector with target config
det = Detector(site_id=..., name='Vehicle', type=DetectorType.yolo, classes=[2,5,7], 
               model_config={'target': 'red car', 'target_class': 2})
db.add(det)

# Notifier (Telegram)
notif = Notifier(site_id=..., name='Telegram', type=NotifierType.telegram,
                 config={'bot_token': '...', 'chat_id': '...'})
db.add(notif)
```

## API Server Management

### Restart Pattern
```bash
# Kill existing
lsof -ti:8080 | xargs kill -9 2>/dev/null; sleep 2

# Start fresh
cd /home/thomas/SuperGuard/superguard-api
python -m uvicorn app.main:app --host 0.0.0.0 --port 8080
```

### CORS Configuration
In `.env` or `app/core/config.py`:
```python
CORS_ORIGINS=["http://localhost:3000","http://localhost:5173","http://localhost:8080","https://dashboard.stmaria.org"]
```

## Actuator Network Updates

### When Network Changes
1. Update IPs in database config JSON
2. MAC addresses stay constant (used for ARP discovery)
3. Test via API: `POST /api/v1/sites/{site_id}/actuators/{id}/test`

## Documentation
Created `DOCS_RU.md` with complete user guide covering:
- Quick start (all 3 services)
- Dashboard sections walkthrough
- Bot commands
- API endpoints with examples
- Localization usage
- Secrets management (GPG)
- Troubleshooting
- Architecture diagram