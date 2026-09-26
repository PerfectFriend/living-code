# ZoneEditor Component Pattern — Canvas Overlay on Video Stream

## Overview
Reusable pattern for drawing polygon zones on live video streams in React/TypeScript dashboards.

## Key Components

### ZoneEditor.tsx
- Canvas overlay positioned absolutely over VideoPlayer component
- Click to add points, drag to move points, Del/Backspace to delete
- Keyboard shortcuts: Enter (finish polygon), Esc (cancel), Ctrl+Z (undo), Ctrl+Shift+Z (redo)
- Fullscreen support with requestFullscreen API
- Real-time visual feedback during drawing

### Zone Data Helpers
```typescript
// Normalize to 0-1 range for storage
normalizeZone(zone: Point[][], videoWidth, videoHeight): Point[][]

// Denormalize from 0-1 to pixel coordinates
denormalizeZone(zone: Point[][], videoWidth, videoHeight): Point[][]

// JSON serialization
zoneToString(zone): string
zoneFromString(str): Point[][]
```

## Integration Pattern
```tsx
<ZoneEditor
  src={camera.stream_url}
  type={camera.type}
  width={camera.width}
  height={camera.height}
  initialZone={zoneFromString(camera.zone)}
  onZoneChange={(newZone) => api.updateCameraZone(camera.id, zoneToString(newZone))}
  className="w-full"
/>
```

## Critical Implementation Details
- Use `document.querySelector('video')` to get video element (not ref forwarding)
- Canvas size matches video intrinsic dimensions (videoWidth/videoHeight)
- requestAnimationFrame loop for smooth rendering
- Pointer-events: none on canvas, pointer-events: auto on control buttons
- Coordinate transformation: clientX/Y → canvas coordinates via getBoundingClientRect()

## Pitfalls Avoided
- ❌ Don't forward ref to VideoPlayer (doesn't accept ref prop)
- ❌ Don't use videoRef.current.querySelector — video renders asynchronously
- ✅ Use document.querySelector('video') in useEffect after VideoPlayer mounts
- ✅ Clamp drag coordinates to canvas bounds
- ✅ Close polygons by duplicating first point at end for rendering