# SuperGuard Login Page (React/Vite) — Complete Mapping Reference

## Overview
React/Vite implementation of the SuperGuard dashboard login page at `http://localhost:3000/login`. Separate from PXNode static HTML login at `http://127.0.0.1:8000/`.

## Architecture

### Background Image
- Full viewport: `position: fixed, top: 0, left: 0, width: 100vw, height: 100vh, z-index: -10`
- `object-fit: cover` — fills viewport, crops to maintain aspect ratio
- Source: `/onboarding-bg.jpg` (1152×768 original)

### Aspect-Ratio Container (Key Innovation)
```tsx
<div style={{
  position: 'absolute',
  top: 0, left: 0,
  width: '100%', height: '100%',
  display: 'flex', justifyContent: 'center', alignItems: 'center',
  pointerEvents: 'none'
}}>
  <div style={{
    position: 'relative',
    width: 'auto', height: 'auto',
    aspectRatio: '1152 / 768',  // Matches source image ratio
    maxWidth: '100%', maxHeight: '100%',
    pointerEvents: 'auto'
  }}>
    {/* Fields positioned in percentage of this container */}
  </div>
</div>
```
This container **exactly tracks the rendered image area** at any viewport size because `object-fit: cover` preserves the image's aspect ratio and centers it.

### Field Coordinates (from GIMP 1152×768 image space)
All positions are percentages of the 1152×768 source image:

| Field | left | top | width | height | Source (px) |
|-------|------|-----|-------|--------|-------------|
| **Username** | 45.57% | 54.04% | 17.36% | 3.91% | 525, 415, 200, 30 |
| **Password** | 48.61% | 61.20% | 10.42% | 3.91% | 560, 470, 120, 30 |

### Input Styling (Completely Invisible)
```tsx
<input style={{
  position: 'absolute',
  left: '45.57%', top: '54.04%',
  width: '17.36%', height: '3.91%',
  background: 'transparent',
  border: 'none',
  borderRadius: '0',
  padding: '0',
  fontSize: '24px',
  color: '#00ff41',
  fontFamily: "'Courier New', 'Monospace', monospace",
  outline: 'none',
  caretColor: '#00ff41',
  textShadow: '0 0 8px #00ff41, 0 0 16px #00ff41',
  letterSpacing: '0.05em',
  WebkitTextFillColor: '#00ff41',
  WebkitBoxShadow: 'none',
  boxShadow: 'none',
  WebkitAppearance: 'none',
  MozAppearance: 'none',
}}
/>
```

### Comprehensive Autofill Protection (CSS in `<style dangerouslySetInnerHTML>`)
```css
input#username, input#password {
  background: transparent !important;
  background-color: transparent !important;
  border: none !important;
  border-radius: 0 !important;
  padding: 0 !important;
  box-shadow: none !important;
  -webkit-box-shadow: none !important;
  -moz-box-shadow: none !important;
  font-family: 'Courier New', 'Monospace', monospace !important;
  font-size: 24px !important;
  color: #00ff41 !important;
  text-shadow: 0 0 8px #00ff41, 0 0 16px #00ff41 !important;
  letter-spacing: 0.05em !important;
  outline: none !important;
  caret-color: #00ff41 !important;
  -webkit-text-fill-color: #00ff41 !important;
  -webkit-appearance: none !important;
  -moz-appearance: none !important;
  appearance: none !important;
}

input#username:-webkit-autofill,
input#password:-webkit-autofill,
input#username:-webkit-autofill:hover,
input#password:-webkit-autofill:hover,
input#username:-webkit-autofill:focus,
input#password:-webkit-autofill:focus,
input#username:-webkit-autofill:active,
input#password:-webkit-autofill:active {
  background: transparent !important;
  background-color: transparent !important;
  -webkit-box-shadow: 0 0 0 1000px transparent !important;
  box-shadow: 0 0 0 1000px transparent !important;
  -webkit-text-fill-color: #00ff41 !important;
  transition: background-color 50000s ease-in-out 0s !important;
}

input#username::placeholder,
input#password::placeholder {
  color: transparent !important;
  background: transparent !important;
}
```

### Service Worker Unregistration (Critical)
```tsx
if (typeof window !== 'undefined' && 'serviceWorker' in navigator) {
  navigator.serviceWorker.getRegistrations().then(registrations => {
    registrations.forEach(reg => reg.unregister());
  });
}
```
**Required because** the PWA Service Worker (`sw.js`) uses cache-first strategy for static assets and serves cached `/` (index.html) which includes the login page. Without unregistration, users see stale builds.

## Deploy Workflow (Mandatory After Every Change)
```bash
cd /home/thomas/SuperGuard/superguard-dashboard
npm run build
# Kill old server
pkill -f "npx serve"
# Start fresh
npx serve -s dist -l 3000 &
# Verify
for i in $(seq 1 5); do
  curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/login | grep -q 200 && break
  sleep 1
done
# Verify bundle content
curl -s http://localhost:3000/assets/Login-*.js | head -c 500
```

## Key Differences from PXNode Login (127.0.0.1:8000)

| Aspect | PXNode (static HTML) | SuperGuard (React/Vite) |
|--------|---------------------|------------------------|
| **Server** | Go binary `./ParanoidX` | `npx serve -s dist` |
| **Coordinates** | calc(%) + px offsets | Pure percentages of 1152×768 |
| **Font size** | 40px (username), 28px (password) | 24px (both) |
| **Eye button** | SVG toggle, 100px from field left | Not implemented yet |
| **Field 3 (Invite)** | `REGISTER BY INVITE` button | Not on login page |
| **SW caching** | None | Must unregister on mount |
| **Deploy** | `go build + nohup` | `npm run build + npx serve` |

## Pitfalls & Gotchas

1. **Service Worker serves stale index.html** — Must unregister SW in Login component mount
2. **Percentage coordinates must be from 1152×768** — Not from scaled/design space
3. **Aspect-ratio container essential** — Without it, fields drift when viewport ≠ image ratio
4. **Autofill yellow requires 3-layer protection** — Inline styles + !important CSS + transition hack
5. **Build output hashes change every build** — Must verify served JS matches new build (curl the Login-*.js)
6. **Force-refresh required** — Browser caches aggressively; Ctrl+Shift+R mandatory

## Verification Checklist
- [ ] Background fills viewport edge-to-edge at all sizes
- [ ] Username field at 45.57% / 54.04% of image area
- [ ] Password field at 48.61% / 61.20% of image area
- [ ] Both fields 24px Courier New, #00ff41, text-shadow
- [ ] Zero backgrounds, borders, shadows visible
- [ ] Autofill shows green text, no yellow highlight
- [ ] Fields track correctly when resizing window
- [ ] SW unregisters on page load (check DevTools Application tab)
- [ ] curl verifies 200 and correct bundle hash