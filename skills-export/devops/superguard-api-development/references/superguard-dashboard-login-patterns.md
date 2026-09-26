# SuperGuard Dashboard Login Page Patterns

## Transparent Input Fields (Zero Autofill)

### CSS for Completely Invisible Inputs with Matrix Green Text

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

/* Autofill Protection - Critical */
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

/* Placeholder Transparency */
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

### React Inline Style Equivalent

```javascript
const invisibleInputStyle = {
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
  WebkitBoxShadow: 'none',
  boxShadow: 'none',
  WebkitAppearance: 'none',
  MozAppearance: 'none',
};
```

### Autofill Protection (Critical)

The combination of `-webkit-box-shadow: 0 0 0 1000px transparent` + `-webkit-text-fill-color` + `transition: background-color 50000s` is the only reliable way to prevent Chrome/Safari yellow autofill backgrounds.

## Source-Coordinate Mapping (object-fit: cover)

### Background Image Setup

```jsx
<img
  id="bg-img"
  src="/onboarding-bg.jpg"
  style={{
    position: 'absolute',
    top: 0,
    left: 0,
    width: '100%',
    height: '100%',
    objectFit: 'cover',
  }}
/>
```

### React Mapping Hook

```typescript
const [imgRect, setImgRect] = useState({ x: 0, y: 0, w: 0, h: 0 });

useEffect(() => {
  const update = () => {
    const img = document.getElementById('bg-img') as HTMLImageElement;
    if (img && img.naturalWidth && img.naturalHeight) {
      const rect = img.getBoundingClientRect();
      setImgRect({ x: rect.left, y: rect.top, w: rect.width, h: rect.height });
    }
  };
  update();
  window.addEventListener('resize', update);
  return () => window.removeEventListener('resize', update);
}, []);
```

### Coordinate Conversion (Source 1152×768)

```typescript
const SRC_W = 1152;
const SRC_H = 768;

// GIMP coordinates (source space)
const USERNAME = { x: 525, y: 415, w: 200, h: 30 };
const PASSWORD = { x: 560, y: 470, w: 120, h: 30 };

const toRendered = (srcX: number, srcY: number, srcW: number, srcH: number) => ({
  left: `${imgRect.x + imgRect.w * (srcX / SRC_W)}px`,
  top: `${imgRect.y + imgRect.h * (srcY / SRC_H)}px`,
  width: `${imgRect.w * (srcW / SRC_W)}px`,
  height: `${imgRect.h * (srcH / SRC_H)}px`,
});
```

### Key Points

1. **Get rendered image rect** via `img.getBoundingClientRect()` - accounts for `object-fit: cover` cropping
2. **Source coordinates** are in original image space (1152×768)
3. **Auto-updates on resize** via `window.addEventListener('resize', update)`
4. **Fields positioned absolute** in viewport pixels using template literals
5. **Red debug backgrounds** (`rgba(255, 0, 0, 0.5)`) on container divs for verification

## Service Worker Unregistration

```typescript
if (typeof window !== 'undefined' && 'serviceWorker' in navigator) {
  navigator.serviceWorker.getRegistrations()
    .then(registrations => registrations.forEach(reg => reg.unregister()));
}
```

Add at component mount to prevent stale SW cache serving old page versions.

## Font Configuration

- **Font**: `'Courier New', 'Monospace', monospace`
- **Size**: 24px (adjustable)
- **Color**: `#00ff41` (matrix green)
- **Glow**: `text-shadow: 0 0 8px #00ff41, 0 0 16px #00ff41`
- **Letter spacing**: `0.05em`