# Onboarding Login Fields - Pixel-Perfect Coordinates & Styling

Created during SuperGuard dashboard onboarding page mapping session (2026-08-23).

## Working Solution (Percentage-Based Coordinates)

### Username field
```tsx
<input
  id="username"
  type="text"
  style={{
    position: 'absolute',
    left: '45.6%',    // 525/1152 ≈ 45.6%
    top: '54.0%',     // 415/768 ≈ 54.0%
    width: '17.4%',   // 200/1152 ≈ 17.4%
    height: '3.9%',   // 30/768 ≈ 3.9%
    background: 'transparent',
    border: 'none',
    borderRadius: '0',
    padding: '0',
    fontSize: '40px',
    color: '#00ff41',
    fontFamily: "'Courier New', 'Monospace', monospace",
    outline: 'none',
    caretColor: '#00ff41',
    textShadow: '0 0 8px #00ff41, 0 0 16px #00ff41',
    letterSpacing: '0.05em',
    WebkitTextFillColor: '#00ff41',
    backgroundColor: 'transparent !important',
    backgroundImage: 'none !important',
    WebkitBoxShadow: 'inset 0 0 0 1000px transparent !important',
    MozBoxShadow: 'inset 0 0 0 1000px transparent !important',
  }}
  placeholder=""
  autoComplete="username"
/>
```

### Password field
```tsx
<input
  id="password"
  type="password"
  style={{
    position: 'absolute',
    left: '48.6%',    // 560/1152 ≈ 48.6%
    top: '61.2%',     // 470/768 ≈ 61.2%
    width: '10.4%',   // 120/1152 ≈ 10.4%
    height: '3.9%',   // 30/768 ≈ 3.9%
    background: 'transparent',
    border: 'none',
    borderRadius: '0',
    padding: '0',
    fontSize: '40px',
    color: '#00ff41',
    fontFamily: "'Courier New', 'Monospace', monospace",
    outline: 'none',
    caretColor: '#00ff41',
    textShadow: '0 0 8px #00ff41, 0 0 16px #00ff41',
    letterSpacing: '0.05em',
    WebkitTextFillColor: '#00ff41',
    backgroundColor: 'transparent !important',
    backgroundImage: 'none !important',
    WebkitBoxShadow: 'inset 0 0 0 1000px transparent !important',
    MozBoxShadow: 'inset 0 0 0 1000px transparent !important',
  }}
  placeholder=""
  autoComplete="current-password"
/>
```

## GIMP Coordinate Reference (Image: 1152×768)

| Field | x | y | width | height | % left | % top | % width | % height |
|-------|---|---|-------|--------|--------|-------|---------|----------|
| Username | 525 | 415 | 200 | 30 | 45.6% | 54.0% | 17.4% | 3.9% |
| Password | 560 | 470 | 120 | 30 | 48.6% | 61.2% | 10.4% | 3.9% |

## Coordinate Conversion Formula
- `left% = x / imageWidth * 100`
- `top% = y / imageHeight * 100`
- `width% = w / imageWidth * 100`
- `height% = h / imageHeight * 100`

## Critical Pitfalls

1. **Pixel coordinates fail on scaling** — use percentage-based positions (% of viewport) instead of fixed design-space pixels
2. **Browser autofill adds yellow background** — must override with:
   - `WebkitTextFillColor: '#00ff41'`
   - `backgroundColor: 'transparent !important'`
   - `backgroundImage: 'none !important'`
   - `WebkitBoxShadow: 'inset 0 0 0 1000px transparent !important'`
   - `MozBoxShadow: 'inset 0 0 0 1000px transparent !important'`
3. **Matrix green styling** requires:
   - `#00ff41` text color
   - `Courier New` font
   - `text-shadow: 0 0 8px #00ff41, 0 0 16px #00ff41`
   - `letter-spacing: 0.05em`
   - `outline: none`
   - `caret-color: #00ff41`
4. **Zero visible UI** — only typed text glows green:
   - `background: transparent`
   - `border: none`
   - `border-radius: 0`
   - `padding: 0`
5. **Background image** must be:
   - `position: fixed`, `top: 0`, `left: 0`
   - `width: 100vw`, `height: 100vh`
   - `object-fit: cover`
   - `z-index: -10`
6. **Deploy law**: Build → Kill old server → Start fresh server → Verify 200 → Then respond