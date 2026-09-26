# SuperGuard Login/Onboarding Page v2 — Complete Implementation Guide

## Context
Login and onboarding pages for SuperGuard dashboard, built with React + Vite. Image-based mapping with exact GIMP coordinates.

## Key Learnings from This Session

### 1. Service Worker Cache Was the Root Cause of Stale Pages
**Problem**: `npx serve` with SW enabled served cached `/` page (old canvas animation) instead of new builds.
**Fix**: Unregister all SWs on login page mount:
```tsx
if (typeof window !== 'undefined' && 'serviceWorker' in navigator) {
  navigator.serviceWorker.getRegistrations().then(regs => 
    regs.forEach(r => r.unregister())
  );
}
```

### 2. Aspect-Ratio Container for Perfect Scaling
**Problem**: Background uses `object-fit: cover` on `100vw × 100vh`, causing crop on non-16:9 viewports. Fields must track the **rendered image area**, not the viewport.
**Solution**: Centered aspect-ratio container (`1152/768`) inside viewport:
```tsx
<div style={{
  position: 'absolute', top: 0, left: 0,
  width: '100%', height: '100%',
  display: 'flex', justifyContent: 'center', alignItems: 'center',
  pointerEvents: 'none',
}}>
  <div style={{
    position: 'relative',
    width: 'auto', height: 'auto',
    aspectRatio: '1152 / 768',  // matches source image
    maxWidth: '100%', maxHeight: '100%',
    pointerEvents: 'auto',
  }}>
    {/* fields go here with percentage positions from GIMP */}
  </div>
</div>
```
Fields inside use percentage positions calculated from **source image dimensions (1152×768)**.

### 3. GIMP Coordinates → Percentages (Source Image Space)
Given GIMP coordinates on 1152×768 source image:
| Field | left | top | width | height |
|-------|------|-----|-------|--------|
| Username | 525 | 415 | 200 | 30 |
| Password | 560 | 470 | 120 | 30 |

Convert to percentages:
```js
const pct = (val, dim) => `${(val / dim * 100).toFixed(2)}%`;
// Username: left: 45.57%, top: 54.04%, width: 17.36%, height: 3.91%
// Password: left: 48.61%, top: 61.20%, width: 10.42%, height: 3.91%
```
These percentages work at **any viewport size** because they're relative to the aspect-ratio container.

### 4. Red Debug Backgrounds for Visual Verification
Wrap each input in a container with `rgba(255, 0, 0, 0.5)`:
```tsx
<div style={{position: 'absolute', left: '45.57%', top: '54.04%', width: '17.36%', height: '3.91%', background: 'rgba(255, 0, 0, 0.5)', pointerEvents: 'none'}}>
  <input style={{position: 'absolute', left: 0, top: 0, width: '100%', height: '100%', ...}} />
</div>
```
Once aligned, remove the red container.

### 5. Complete Invisible Input Styling (Matrix Green)
```tsx
const invisibleStyle = {
  position: 'absolute', left: 0, top: 0, width: '100%', height: '100%',
  background: 'transparent', border: 'none', borderRadius: '0', padding: '0',
  fontSize: '24px', color: '#00ff41',
  fontFamily: "'Courier New', 'Monospace', monospace",
  outline: 'none', caretColor: '#00ff41',
  textShadow: '0 0 8px #00ff41, 0 0 16px #00ff41',
  letterSpacing: '0.05em',
  WebkitTextFillColor: '#00ff41',
  WebkitBoxShadow: 'none', boxShadow: 'none',
  WebkitAppearance: 'none', MozAppearance: 'none', appearance: 'none',
};
```

### 6. Autofill Protection (Comprehensive)
```css
input#username, input#password {
  background: transparent !important;
  background-color: transparent !important;
  -webkit-box-shadow: none !important;
}
input#username:-webkit-autofill,
input#password:-webkit-autofill {
  background: transparent !important;
  background-color: transparent !important;
  -webkit-box-shadow: 0 0 0 1000px transparent !important;
  -webkit-text-fill-color: #00ff41 !important;
  transition: background-color 50000s ease-in-out 0s !important;
}
input#username::placeholder, input#password::placeholder {
  color: transparent !important;
}
```

### 7. Font Spec (Match Reference Page)
- **Family**: `Courier New`, `Monospace`, `monospace`
- **Size**: `24px` (not 40px — matches 127.0.0.1:8000 reference)
- **Color**: `#00ff41` (matrix green)
- **Glow**: `text-shadow: 0 0 8px #00ff41, 0 0 16px #00ff41`
- **Letter-spacing**: `0.05em`

### 8. Deployment Verification Checklist
```bash
# 1. Build
cd superguard-dashboard && npm run build

# 2. Kill old server
lsof -ti:3000 | xargs kill -9

# 3. Start fresh server
npx serve -s dist -l 3000 &

# 4. Verify bundle contains new code
curl -s http://localhost:3000/assets/Login-*.js | grep -c "rgba(255, 0, 0, 0.5)"

# 5. Force-refresh browser (Ctrl+Shift+R)
```

## Common Pitfalls

| Pitfall | Symptom | Fix |
|---------|---------|-----|
| Fields off-screen | Pixel coordinates used instead of percentages | Use GIMP image-space percentages inside aspect-ratio container |
| Stale page shown | Force-refresh doesn't help | SW caching — unregister in component |
| Yellow autofill bg | Chrome ignores transparent bg | `-webkit-box-shadow: 0 0 0 1000px transparent !important` |
| Font too large/small | Hardcoded px instead of reference | Use 24px to match 127.0.0.1:8000 |
| Fields don't scale | Fixed px coords on viewport | Use % coords in aspect-ratio container |
| White margins on bg | `object-fit: cover` on viewport | Background on full viewport, fields in centered aspect-ratio container |

## Debug Workflow
1. **Red backgrounds** → verify exact position
2. **Adjust percentages** by ±0.1% until pixel-perfect
3. **Remove red containers** → keep only invisible inputs
4. **Force-refresh** → verify final result