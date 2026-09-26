# Onboarding Page Pixel-Perfect Mapping Workflow

Created during SuperGuard dashboard onboarding page mapping session (2026-08-23).

## Context
User needed to precisely position 3 form fields (username, password, register button) and an invisible toggle button over a background image. Used absolute pixel positioning with inline styles.

## Key Patterns

### Form Container Positioning
```tsx
<form className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-20 w-full max-w-md px-4 flex flex-col gap-6 translate-y-[40px]">
```
- Centered with `left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2`
- Vertical offset via `translate-y-[40px]`
- Gap between fields: `gap-6` (24px)

### Individual Field Positioning
```tsx
<motion.div
  style={{ width: '280px', marginLeft: 'calc(50% + 70px - 140px)' }}
>
```
- Fixed pixel width
- Horizontal centering via `calc(50% + offset - halfWidth)`

### Toggle Button (Eye Icon) Positioning
```tsx
<button
  style={{
    position: 'absolute',
    right: '-60px',        // negative = LEFT of field edge
    top: '50%',
    transform: 'translateY(-50%)',
    width: '60px',
    height: '60px',
    background: 'rgba(255, 0, 0, 0.5)',  // visible during mapping
    border: '2px solid #ff0000',
    zIndex: 10
  }}
/>
```
- **Negative `right` moves LEFT** (outside field), positive moves RIGHT
- Vertical centering: `top: '50%'` + `transform: 'translateY(-50%)'`
- Red background/border only during mapping phase

## MapGrid Overlay (Full-Screen)
```tsx
<div
  style={{
    position: 'fixed',
    inset: 0,
    zIndex: 9999,
    pointerEvents: 'none',
    backgroundImage: `
      linear-gradient(rgba(255,255,255,0.4) 1px, transparent 1px),
      linear-gradient(90deg, rgba(255,255,255,0.4) 1px, transparent 1px)
    `,
    backgroundSize: '10px 10px',
    backgroundPosition: '0 0'
  }}
/>
```
- 10px grid, 1px white lines, semi-transparent
- `zIndex: 9999` covers everything
- `pointerEvents: 'none'` doesn't block clicks

## Deployment Law (Global)
**Build → Kill old server → Start fresh server → Verify 200 → Then respond**

```bash
cd /home/thomas/SuperGuard/superguard-dashboard
npm run build
# kill existing serve process
npx serve -s dist -l 3000
curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/
```

## Pitfalls
- Service Worker caches old build — must kill server process, not just rebuild
- Negative `right` values move element LEFT (outside), positive moves RIGHT
- Must deploy BEFORE responding to user
- Don't suggest Ctrl+Shift+R — user handles refresh themselves