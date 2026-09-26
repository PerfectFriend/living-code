# Leaflet Map Integration Patterns (react-leaflet)

## Setup
```bash
npm install leaflet react-leaflet @types/leaflet
```

## Import & CSS Fix
```typescript
import { MapContainer, TileLayer, Marker, Popup, CircleMarker, useMapEvents } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';

// Fix default marker icons (CDN URLs)
delete (L.Icon.Default.prototype as any)._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});
```

## MapContainer with State Persistence
```typescript
const [mapView, setMapView] = useState<{center: [number, number], zoom: number}>(() => {
  const saved = localStorage.getItem('sitesMapView');
  return saved ? JSON.parse(saved) : { center: [55.7558, 37.6176], zoom: 3 };
});

// Save on change
useEffect(() => {
  localStorage.setItem('sitesMapView', JSON.stringify(mapView));
}, [mapView]);

// In JSX
<MapContainer
  center={mapView.center}
  zoom={mapView.zoom}
  scrollWheelZoom={true}
  style={{ width: '100%', height: '500px' }}
>
  <TileLayer
    url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
    attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  />
  <MapViewHandler />
  {sites.map(site => (
    <CircleMarker
      key={site.id}
      center={[site.latitude, site.longitude]}
      radius={8}
      pathOptions={{
        color: '#fff',
        weight: 2,
        fillColor: getCircleColor(site.status),
        fillOpacity: 0.9,
        className: site.status === 'alarm' || site.status === 'fault' ? 'pulse-marker' : '',
      }}
    >
      <Popup>
        <strong>{site.name}</strong><br/>
        {getStatusLabel(site)}
        <br/>
        <small>Lat: {site.latitude.toFixed(4)}, Lng: {site.longitude.toFixed(4)}</small>
      </Popup>
    </CircleMarker>
  ))}
</MapContainer>
```

## MapViewHandler (Captures pan/zoom changes)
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

## Status Markers with Pulse Animation
```typescript
const getCircleColor = (status: string) => {
  if (status === 'alarm') return '#ff2222';    // Red - alarm
  if (status === 'fault') return '#ffaa00';    // Yellow - equipment fault
  return '#44cc44';                             // Green - all OK
};

// CSS for pulse animation (inline style block)
<style>{`
  .pulse-marker {
    animation: pulse 1.5s infinite;
  }
  @keyframes pulse {
    0% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.6; transform: scale(1.3); }
    100% { opacity: 1; transform: scale(1); }
  }
  .leaflet-container { font-family: inherit; }
  .leaflet-popup-content-wrapper { border-radius: 8px; }
  .leaflet-popup-content { margin: 8px 12px; line-height: 1.4; }
`}</style>
```

## Key Differences from Custom Implementation
| Custom CSS/JS | Leaflet/React-Leaflet |
|---------------|----------------------|
| Manual tile URL math | `<TileLayer url="..."/>` |
| Wheel/drag handlers | `scrollWheelZoom={true}` native |
| `%` position calc | `center={[lat, lng]}` native |
| Manual localStorage | `useMapEvents({ moveend })` |
| No popups | `<Popup>` component |
| No scale/CRS handling | Built-in Web Mercator |