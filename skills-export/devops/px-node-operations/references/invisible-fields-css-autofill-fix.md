# Invisible Fields — CSS Autofill Fix Pattern

## Problem
Browser autofill (Chrome/Safari) injects yellow background (`#ffff00` / `#ffffe0`) and overrides `background-color` on `<input type="text">` and `<input type="password">` even when `background: transparent` is set. This breaks the "completely invisible" field design.

## Solution — Aggressive `!important` CSS Rules

### Required CSS (inject via `<style dangerouslySetInnerHTML>` or global CSS)
```css
/* Base invisibility — applies to ALL states */
input#username,
input#password {
  background: transparent !important;
  background-color: transparent !important;
  border: none !important;
  border-radius: 0 !important;
  padding: 0 !important;
  box-shadow: none !important;
  -webkit-box-shadow: none !important;
  -moz-box-shadow: none !important;
  font-family: 'Courier New', 'Monospace', monospace !important;
  font-size: 40px !important;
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

/* Autofill state — Chrome/Safari injects styles via pseudo-classes */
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
  /* The key fix: massive inset box-shadow with transparent color overrides autofill yellow */
  -webkit-box-shadow: 0 0 0 1000px transparent !important;
  box-shadow: 0 0 0 1000px transparent !important;
  -webkit-text-fill-color: #00ff41 !important;
  transition: background-color 50000s ease-in-out 0s !important;
}

/* Placeholder — hide completely */
input#username::placeholder,
input#password::placeholder {
  color: transparent !important;
  background: transparent !important;
}
input#username:-ms-input-placeholder,
input#password:-ms-input-placeholder {
  color: transparent !important;
  background: transparent !important;
}
```

### Inline Style Backup (for React `style` prop)
```typescript
const invisibleInputStyle = {
  background: 'transparent',
  backgroundColor: 'transparent',
  border: 'none',
  borderRadius: '0',
  padding: '0',
  boxShadow: 'none',
  WebkitBoxShadow: 'none',
  MozBoxShadow: 'none',
  WebkitTextFillColor: '#00ff41',
  WebkitAppearance: 'none',
  MozAppearance: 'none',
  appearance: 'none',
};
```

## Why This Works

| Technique | Purpose |
|-----------|---------|
| `background: transparent !important` | Overrides user-agent stylesheet |
| `-webkit-box-shadow: 0 0 0 1000px transparent` | Chromium draws autofill yellow as a massive inset box-shadow; this covers it with transparent |
| `-webkit-text-fill-color: #00ff41` | Forces text color even during autofill |
| `transition: background-color 50000s` | Delays any background transition effectively forever |
| `-webkit-appearance: none` | Removes native input styling (rounded corners, etc.) |
| `caret-color: #00ff41` | Keeps cursor green |

## Positioning — GIMP Coordinates to CSS Percentages

Given a background image designed at **1152×768** (GIMP native resolution):

1. **Open in GIMP** → click field corners → note `X,Y` in pixels
2. **Convert to percentages** from viewport center:
   ```javascript
   // GIMP coordinates (image space)
   const USERNAME = { x: 525, y: 415, w: 200, h: 30 }; // example
   const PASSWORD = { x: 560, y: 470, w: 120, h: 30 };
   
   // Convert to viewport percentages (1152×768 → 100vw×100vh)
   const leftPct = (x / 1152) * 100;
   const topPct = (y / 768) * 100;
   const widthPct = (w / 1152) * 100;
   const heightPct = (h / 768) * 100;
   ```

3. **Use in CSS `calc()` or React percentage strings:**
   ```tsx
   <input style={{
     position: 'absolute',
     left: '45.57%',   // (525/1152)*100
     top: '54.03%',    // (415/768)*100
     width: '17.36%',  // (200/1152)*100
     height: '3.91%',  // (30/768)*100
   }} />
   ```

## Background Image — Full Viewport Coverage
```tsx
<div style={{ position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh', zIndex: -10 }}>
  <img src="/onboarding-bg.jpg" alt="" style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', objectFit: 'cover' }} />
</div>
```
- `100vw`/`100vh` ensures full viewport
- `object-fit: cover` scales image to cover both dimensions, cropping if needed
- No scaling container needed — percentages on inputs scale naturally

## Deployment Verification
```bash
# Build
cd dashboard && npm run build

# Kill old server, start fresh
pkill -f "serve -s dist" 2>/dev/null; npx serve -s dist -l 3000 &

# Verify bundle contains autofill fix
curl -s http://localhost:3000/assets/Login-*.js | grep -c "1000px transparent"
# Should return >0
```

## Related
- `references/invisible-onboarding-fields-pattern.md` — base pattern
- `references/login-page-mapping-pattern.md` — calc-based positioning
- `references/docker-free-dashboard-deployment.md` — local serve workflow