# Collapsible Sites Map Pattern

## Problem
Full-screen Leaflet map on Sites page blocks scrolling and covers the edit modal. User wants map hidden by default, shown on demand.

## Solution: Collapsible Map Section

### State
```typescript
const [showMap, setShowMap] = useState(false);  // Hidden by default
```

### Header Controls
```tsx
<div style={{ padding: '12px 16px', borderBottom: '1px solid var(--border)', 
              display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
  <h3 style={{ margin: 0, fontSize: '16px' }}>{t(locale, 'sites.map_title')}</h3>
  <div style={{ display: 'flex', gap: '8px', alignItems: 'center', flexWrap: 'wrap' }}>
    {!showMap && (
      <button className="btn btn-primary" onClick={() => setShowMap(true)}>
        🗺️ {t(locale, 'sites.show_map')}
      </button>
    )}
    {showMap && (
      <>
        <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '13px', color: 'var(--muted-foreground)' }}>
          🔊 {t(locale, 'sites.alarm_sound')}: 
          <input type="file" accept="audio/*" onChange={handleAlarmSoundChange} style={{ marginLeft: '8px' }} />
        </label>
        <label style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '13px', color: 'var(--muted-foreground)' }}>
          ⚠️ {t(locale, 'sites.fault_sound')}: 
          <input type="file" accept="audio/*" onChange={handleFaultSoundChange} style={{ marginLeft: '8px' }} />
        </label>
        <button className="btn btn-ghost" onClick={() => setShowMap(false)}>
          {t(locale, 'sites.hide_map')}
        </button>
      </>
    )}
  </div>
</div>
```

### Conditional Map Rendering
```tsx
{showMap && (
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
      {sites?.filter(s => s.latitude !== null && s.longitude !== null).map(site => (
        <CircleMarker
          key={site.id}
          center={[site.latitude, site.longitude]}
          radius={8}
          pathOptions={{
            color: '#fff',
            weight: 2,
            fillColor: getCircleColor(getSiteStatusColor(site)),
            fillOpacity: 0.9,
            className: ['alarm', 'fault'].includes(getSiteStatusColor(site)) ? 'pulse-marker' : '',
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
    <style>{`...pulse animation CSS...`}</style>
    {/* Legend overlay */}
    <div style={{ position: 'absolute', bottom: '12px', right: '12px', zIndex: 1000, ... }}>
      {/* Legend items */}
    </div>
  </div>
)}
```

### i18n Keys Added
```typescript
'sites.show_map': 'Show Map',     // EN
'sites.hide_map': 'Hide Map',     // EN
'sites.show_map': 'Показать карту', // RU
'sites.hide_map': 'Скрыть карту',   // RU
```

## Benefits
- Map doesn't block page scrolling when collapsed
- Edit modal (SiteForm) no longer covered by map
- Sound controls only visible when map is open
- Map state (center/zoom) still persisted in localStorage
- Cleaner initial page load