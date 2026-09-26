# Pixel-Perfect UI Mapping Workflow (MapGrid)

## Overview
This reference documents the mapping workflow developed for precise UI element positioning on background images in SuperGuard dashboard.

## MapGrid Overlay

### Implementation
A full-screen 10px grid overlay for pixel-perfect mapping:

```tsx
{/* MAPGRID OVERLAY - 10px grid for pixel-perfect mapping */}
<div
  style={{
    position: 'fixed',
    inset: 0,
    zIndex: 9999,
    pointerEvents: 'none',
    backgroundImage: `
      linear-gradient(rgba(255,0,0,0.3) 1px, transparent 1px),
      linear-gradient(90deg, rgba(255,0,0,0.3) 1px, transparent 1px)
    `,
    backgroundSize: '10px 10px',
    backgroundPosition: '0 0'
  }}
/>
```

**Key properties:**
- `zIndex: 9999` - above all content
- `pointerEvents: 'none'` - doesn't block clicks
- `inset: 0` - full viewport coverage
- Red grid lines at 10px intervals (`rgba(255,0,0,0.3)`)

### Toggle Button for Mapping
During mapping phase, the password toggle button gets visible styling:

```tsx
style={{
  position: 'absolute',
  right: '-10px',  // 10px from field edge
  top: '50%',
  transform: 'translateY(-50%)',
  width: '80px',
  height: '80px',
  background: 'rgba(255, 0, 0, 0.5)',  // visible for mapping
  border: '2px solid #ff0000',
  padding: '0',
  margin: '0',
  cursor: 'pointer',
  zIndex: 10
}}
```

## Positioning Conventions

### Absolute Pixel Positioning
All positioning done in **absolute pixels**, not percentages or calc():
- `marginLeft: '170px'` - from center (password field)
- `right: '-10px'` - 10px outside field edge (toggle button)
- `marginTop: '10px'` - vertical offset

### Field Dimensions (Fixed Pixels)
- Username field: `280px` width
- Password field: `180px` width  
- Toggle button: `80x80px` (centered vertically)

### Container Offset
Form container shifted down 40px from center:
```tsx
translate-y-[40px]  // 40px down from viewport center
```

## Deployment Protocol (Global Law)

**Every change must follow:**
1. `npm run build` - compile
2. Kill old serve process
3. Start fresh `npx serve -s dist -l 3000`
4. Verify `curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/` returns 200
5. **Then** respond to user

## Mapping Session Log

| Element | X Position | Y Position | Size | Notes |
|---------|------------|------------|------|-------|
| Username field | center + 70px | center + 40px | 280x48px | Matrix font, green text |
| Password field | center + 170px | center + 50px | 180x48px | Smaller font, same style |
| Toggle button | right of password -10px | centered | 80x80px | Red bg for mapping |
| Register button | center | below password | full width | Transparent |

## Removal After Mapping
When mapping complete:
1. Remove MapGrid overlay div
2. Remove red background/border from toggle button
3. Set toggle button back to transparent
4. Rebuild and deploy