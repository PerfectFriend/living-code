# Sites Page Map with Real-Time Status Markers

## Complete Sites Page Pattern

### Imports & Setup
```typescript
import { MapContainer, TileLayer, CircleMarker, Popup, useMapEvents } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';

// Fix default marker icons
delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});
```

### State
```typescript
const { data: sites, loading, error, refetch } = useApi(() => sitesApi.list());

// Map view persisted in localStorage
const [mapView, setMapView] = useState<{center: [number, number], zoom: number}>(() => {
  const saved = localStorage.getItem('sitesMapView');
  return saved ? JSON.parse(saved) : { center: [55.7558, 37.6176], zoom: 3 };
});

// Audio for alerts
const alarmAudioRef = useRef<HTMLAudioElement | null>(null);
const faultAudioRef = useRef<HTMLAudioElement | null>(null);
const [alarmSound, setAlarmSound] = useState(() => localStorage.getItem('alarmSound') || '');
const [faultSound, setFaultSound] = useState(() => localStorage.getItem('faultSound') || '');
const [lastAlarmPlayed, setLastAlarmPlayed] = useState<number>(0);
```

### Map View Persistence
```typescript
useEffect(() => {
  localStorage.setItem('sitesMapView', JSON.stringify(mapView));
}, [mapView]);
```

### Audio Initialization & Alert Logic
```typescript
// Initialize audio elements
useEffect(() => {
  if (alarmSound) {
    alarmAudioRef.current = new Audio(alarmSound);
    alarmAudioRef.current.loop = true;
  }
  if (faultSound) {
    faultAudioRef.current = new Audio(faultSound);
    faultAudioRef.current.loop = true;
  }
}, [alarmSound, faultSound]);

// Check statuses and play sounds
useEffect(() => {
  if (!sites || sites.length === 0) return;
  
  const hasAlarm = sites.some((s: any) => s.active_alarms > 0);
  const hasFault = sites.some((s: any) => {
    const camFault = s.camera_count > 0 && (s.cameras_online || 0) < s.camera_count;
    const actFault = s.actuator_count > 0 && (s.actuators_online || 0) < s.actuator_count;
    return camFault || actFault;
  });

  if (hasAlarm && alarmAudioRef.current) {
    const now = Date.now();
    if (now - lastAlarmPlayed > 5000) {
      alarmAudioRef.current.play().catch(() => {});
      setLastAlarmPlayed(now);
    }
  } else if (alarmAudioRef.current) {
    alarmAudioRef.current.pause();
    alarmAudioRef.current.currentTime = 0;
  }

  if (hasFault && faultAudioRef.current && !hasAlarm) {
    faultAudioRef.current.play().catch(() => {});
  } else if (faultAudioRef.current) {
    faultAudioRef.current.pause();
    faultAudioRef.current.currentTime = 0;
  }
}, [sites, lastAlarmPlayed]);
```

### Sound File Upload Handlers
```typescript
const handleAlarmSoundChange = (e: React.ChangeEvent<HTMLInputElement>) => {
  const f = e.target.files?.[0];
  if (f) { const url = URL.createObjectURL(f); setAlarmSound(url); localStorage.setItem('alarmSound', url); }
};

const handleFaultSoundChange = (e: React.ChangeEvent<HTMLInputElement>) => {
  const f = e.target.files?.[0];
  if (f) { const url = URL.createObjectURL(f); setFaultSound(url); localStorage.setItem('faultSound', url); }
};
```

### Map View Handler
```typescript
const MapViewHandler = () => {
  const map = useMapEvents({
    moveend: () => {
      const center = map.getCenter();
      const zoom = map.getZoom();
      setMapView({ center: [center.lat, center.lng], zoom });
    }
  });
  return null;
};
```

### Status Color/Label Functions
```typescript
const getSiteStatusColor = (site: any) => {
  if (site.active_alarms > 0) return 'alarm';
  const camFault = site.camera_count > 0 && (site.cameras_online || 0) < site.camera_count;
  const actFault = site.actuator_count > 0 && (site.actuators_online || 0) < site.actuator_count;
  if (camFault || actFault) return 'fault';
  return 'ok';
};

const getCircleColor = (status: string) => {
  if (status === 'alarm') return '#ff2222';
  if (status === 'fault') return '#ffaa00';
  return '#44cc44';
};

const getStatusLabel = (site: any) => {
  const status = getSiteStatusColor(site);
  if (status === 'alarm') return t(locale, 'sites.status_alarm');
  if (status === 'fault') return t(locale, 'sites.status_fault');
  return t(locale, 'sites.status_ok');
};
```

### JSX Map Component
```jsx
<div style={{ width: '100%', height: '500px' }}>
  <MapContainer
    center={mapView.center}
    zoom={mapView.zoom}
    scrollWheelZoom={true}
    style={{ width: '100%', height: '100%' }}
  >
    <TileLayer
      url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    />
    <MapViewHandler />
    {sites?.filter(s => s.latitude !== null && s.longitude !== null).map(site => {
      const status = getSiteStatusColor(site);
      return (
        <CircleMarker
          key={site.id}
          center={[site.latitude, site.longitude]}
          radius={8}
          pathOptions={{
            color: '#fff',
            weight: 2,
            fillColor: getCircleColor(status),
            fillOpacity: 0.9,
            className: status === 'alarm' || status === 'fault' ? 'pulse-marker' : '',
          }}
        >
          <Popup>
            <strong>{site.name}</strong><br/>
            {getStatusLabel(site)}
            <br/>
            <small>Lat: {site.latitude.toFixed(4)}, Lng: {site.longitude.toFixed(4)}</small>
          </Popup>
        </CircleMarker>
      );
    })}
  </MapContainer>
  <style>{`
    .pulse-marker { animation: pulse 1.5s infinite; }
    @keyframes pulse {
      0% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.6; transform: scale(1.3); }
      100% { opacity: 1; transform: scale(1); }
    }
    .leaflet-container { font-family: inherit; }
    .leaflet-popup-content-wrapper { border-radius: 8px; }
    .leaflet-popup-content { margin: 8px 12px; line-height: 1.4; }
  `}</style>
  {/* Legend */}
  <div style={{ position: 'absolute', bottom: '12px', right: '12px', zIndex: 1000, ... }}>
    <div style={{ display: 'flex', gap: '8px', background: 'rgba(0,0,0,0.7)', color: 'white', padding: '6px 10px', borderRadius: '6px', fontSize: '12px' }}>
      <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
        <span style={{ width: '12px', height: '12px', borderRadius: '50%', background: '#44cc44', border: '2px solid white' }}></span>
        {t(locale, 'sites.status_ok')}
      </span>
      <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
        <span style={{ width: '12px', height: '12px', borderRadius: '50%', background: '#ffaa00', border: '2px solid white', animation: 'pulse 1.5s infinite' }}></span>
        {t(locale, 'sites.status_fault')}
      </span>
      <span style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
        <span style={{ width: '12px', height: '12px', borderRadius: '50%', background: '#ff2222', border: '2px solid white', animation: 'pulse 1.5s infinite' }}></span>
        {t(locale, 'sites.status_alarm')}
      </span>
    </div>
  </div>
</div>
```

### Sound Upload Controls (in header)
```jsx
<label>
  🔊 {t(locale, 'sites.alarm_sound')}: 
  <input type="file" accept="audio/*" onChange={handleAlarmSoundChange} style={{ marginLeft: '8px' }} />
</label>
<label>
  ⚠️ {t(locale, 'sites.fault_sound')}: 
  <input type="file" accept="audio/*" onChange={handleFaultSoundChange} style={{ marginLeft: '8px' }} />
</label>
```

### Required i18n Keys
```typescript
// English
'sites.map_title': 'Sites Map',
'sites.alarm_sound': 'Alarm Sound',
'sites.fault_sound': 'Fault Sound',
'sites.status_ok': 'All OK',
'sites.status_fault': 'Equipment Fault',
'sites.status_alarm': 'ALARM!!!',

// Russian
'sites.map_title': 'Карта объектов',
'sites.alarm_sound': 'Звук тревоги',
'sites.fault_sound': 'Звук аварии',
'sites.status_ok': 'Всё ОК',
'sites.status_fault': 'Авария оборудования',
'sites.status_alarm': 'ТРЕВОГА!!!',
```

## Logic Summary
| Condition | Marker | Color | Animation | Audio |
|-----------|--------|-------|-----------|-------|
| `active_alarms > 0` | CircleMarker | Red `#ff2222` | Pulse | Alarm sound (looped) |
| Camera/actuator offline | CircleMarker | Yellow `#ffaa00` | Pulse | Fault sound (looped) |
| All OK | CircleMarker | Green `#44cc44` | None | None |

Priority: Alarm > Fault > OK (red overrides yellow overrides green for audio)