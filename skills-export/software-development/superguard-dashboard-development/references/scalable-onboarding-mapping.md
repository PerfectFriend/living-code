# Scalable Onboarding Mapping Architecture

## Overview
Complete redesign of the SuperGuard onboarding/login page with a **scalable coordinate system** where all elements (background, MapGrid, form fields, buttons) scale together without drift.

## Design Resolution
- **Base**: 1920×1080 design pixels
- **Center**: (960, 540)
- **Scale factor**: `Math.min(viewportWidth/1920, viewportHeight/1080)`
- **Transform**: `transform: scale(${scale})` with `transformOrigin: 'top left'`

## Architecture

### Scaled Container
```tsx
<div style={{
  position: 'fixed',
  top: 0, left: 0,
  width: 1920, height: 1080,
  transform: `scale(${scale})`,
  transformOrigin: 'top left',
  pointerEvents: 'none'
}}>
  {/* All children positioned in design pixels */}
</div>
```

### MapGrid Overlay
- **Background-image on scaled container** (not separate fixed element)
- 10px grid: `linear-gradient(rgba(255,255,255,0.15) 1px, transparent 1px)`
- Scales with everything — **never drifts from mapping**
- `pointerEvents: 'none'`

### Form Fields (Invisible, Matrix Green Text Only)
```tsx
<input
  style={{
    width: '100%', height: '100%',
    background: 'transparent',
    border: 'none', outline: 'none', borderRadius: '0',
    padding: '0',
    fontSize: `${24 * scale}px`, // Scales with container
    color: '#00ff41',
    fontFamily: '"JetBrains Mono", "Fira Code", "Source Code Pro", monospace',
    textShadow: '0 0 10px #00ff41, 0 0 20px #00ff41',
    letterSpacing: '0.1em',
    caretColor: '#00ff41',
    WebkitTextFillColor: '#00ff41',
    backgroundColor: 'transparent !important',
  }}
/>
```

### Field Layout (Design Coordinates)
| Element | X | Y (from center) | Width |
|---------|---|-----------------|-------|
| Username | 960 - 200 | -120 | 400px |
| Password | 960 - 200 | 0 | 400px |
| Register | 960 - 150 | +100 | 300px |

### Toggle Button
- 50×50 design pixels
- Absolute positioned at password field right edge: `right: 0, top: 50%, transform: translateY(-50%)`
- Width/height compensate for parent scale: `${50 / scale}px`

## Deploy Workflow (Mandatory)
```bash
cd /home/thomas/SuperGuard/superguard-dashboard
npm run build
# Kill old server
# Start fresh: npx serve -s dist -l 3000
# Verify: curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/
```

## Key Fixes Applied
1. **Auth payload**: Changed `{email, password}` → `{username, password}` in `api.ts` and `useApiData.ts`
2. **Enter key login**: Triggers form submit, 30s error countdown auto-clears fields
3. **Russian color names**: Added feminine forms to COLOR_MAP (`красная`, `жёлтая`, `зелёная`, `синяя`, `белая`, `чёрная`)

## Pixel-Perfect Mapping Rules
- All coordinates in **design pixels** (1920×1080)
- MapGrid is **background-image** on scaled container
- Never use `fixed` positioning for mapped elements — use `absolute` inside scaled container
- Font sizes scale with container: `${baseSize * scale}px`
- Toggle button dimensions compensate: `${designSize / scale}px`