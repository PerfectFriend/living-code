# Oxrana Map + Sounds & Radio System

## Overview
Implemented in Cycle 2: Interactive OpenStreetMap on Oxrana page with real-time site status pins, audio alerts, and internet radio. System page tab for radio/sound configuration.

## Components

### 1. Oxrana Page (`Oxrana.tsx`)
- Full-width map below status cards
- Fullscreen button (Maximize2)
- Color-coded CircleMarkers:
  - 🟢 Green: all equipment online, no alarms → radio auto-plays
  - 🟡 Yellow: equipment offline/degraded → warning sound  
  - 🔴 Red: perimeter alarm triggered → alarm sound
- Real-time polling: equipment health every 30s via `/api/v1/sites/{id}/equipment/health`
- Audio integration: sounds from `/api/v1/sounds/{alarm|warning|all-clear}`, radio from configured stream
- Fullscreen mode: radio toggle + larger map

### 2. SiteMap Component (embedded in Oxrana)
```typescript
// Parent passes props, SiteMap uses useMapEvents (not nested component)
<SiteMap 
  sites={sitesWithAlarms} 
  isFullscreen={isFullscreen}
  onFullscreenChange={setIsFullscreen}
  radioPlaying={radioPlaying}
  onRadioToggle={setRadioPlaying}
/>

// useMapEvents for click handling
const map = useMapEvents({
  click: () => { setSelectedSite(null); selectedSiteRef.current = null; }
});

// Markers with cleanup
useEffect(() => {
  markersRef.current.forEach(m => map.removeLayer(m));
  markersRef.current = sites.map(site => {
    const color = site.active_alarms > 0 ? 'red' 
      : (site.equipment_online < site.equipment_total ? 'yellow' : 'green');
    const marker = L.circleMarker([site.latitude, site.longitude], {
      radius: 12, fillColor: color, color: '#fff', weight: 2, fillOpacity: 0.9
    }).addTo(map);
    marker.on('click', () => { setSelectedSite(site); });
    return marker;
  });
}, [sites, map]);
```

### 3. SoundUploadCard (`System.tsx` tab "sounds")
```typescript
function SoundUploadCard({ label, description, soundType, icon }) {
  const [uploading, setUploading] = useState(false);
  const [soundExists, setSoundExists] = useState(false);
  const [playing, setPlaying] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const checkSound = async () => {
    const res = await fetch(`/api/v1/sounds/${soundType}`, { method: 'HEAD' });
    setSoundExists(res.ok);
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file?.name.endsWith('.mp3')) return alert('Only MP3');
    const formData = new FormData();
    formData.append('file', file);
    await fetch(`/api/v1/sounds/${soundType}/upload`, { method: 'POST', body: formData });
    await checkSound();
  };

  const handlePlay = async () => {
    if (audioRef.current) { audioRef.current.pause(); setPlaying(false); return; }
    audioRef.current = new Audio(`/api/v1/sounds/${soundType}`);
    await audioRef.current.play();
    audioRef.current.onended = () => { setPlaying(false); audioRef.current = null; };
  };
}
```

### 4. Backend Endpoints (`sounds.py`)
```
GET  /api/v1/sounds/config           - radio + sounds config
POST /api/v1/sounds/radio            - update radio config
GET  /api/v1/sounds/alarm            - serve alarm.mp3
GET  /api/v1/sounds/warning          - serve warning.mp3
GET  /api/v1/sounds/all-clear        - serve all_clear.mp3
POST /api/v1/sounds/alarm/upload     - upload alarm.mp3
POST /api/v1/sounds/warning/upload   - upload warning.mp3
POST /api/v1/sounds/all-clear/upload - upload all_clear.mp3
DELETE /api/v1/sounds/alarm          - delete alarm.mp3
DELETE /api/v1/sounds/warning        - delete warning.mp3
DELETE /api/v1/sounds/all-clear      - delete all_clear.mp3
GET  /api/v1/sounds/radio/channels   - DI.FM channel list (15+ SomaFM presets)
```

### 5. Config (.env)
```env
RADIO_URL=http://ice1.somafm.com/groovesalad-128-mp3
RADIO_ENABLED=false
RADIO_VOLUME=0.5
ALARM_SOUND_PATH=./sounds/alarm.mp3
WARNING_SOUND_PATH=./sounds/warning.mp3
ALL_CLEAR_SOUND_PATH=./sounds/all_clear.mp3
```

### 6. DI.FM / SomaFM Channels (15 presets)
- Groove Salad (Ambient/Chill)
- Drone Zone (Ambient/Drone)
- Space Station Soma (Ambient/Space)
- Lush (Trance/Female Vocals)
- Deep Space One (Ambient/Deep)
- DEF CON Radio (Hacker/Tech)
- Secret Agent (Spy/Electronic)
- cliqhop idm (IDM/Glitch)
- Beat Blender (Downtempo)
- Suburbs of Goa (Psybient)
- Metal Detector (Metal)
- Digitalis (Electronic)
- PopTron (Electropop)
- Mission Control (Space/Ambient)
- Folk Forward (Folk/Indie)

### Pitfalls Fixed
| Issue | Root Cause | Fix |
|-------|------------|-----|
| Nested component calling hooks | MapClickHandler inside SiteMap | Move useMapEvents to parent SiteMap |
| Markers not updating | No cleanup | markersRef.current.forEach(m => map.removeLayer(m)) |
| Audio autoplay blocked | Browser policy | Load on mount, play only in fullscreen via user interaction |
| Radio not auto-start | Missing state tracking | Poll equipment health, check allGreen condition |