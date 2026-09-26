# Pixel-Perfect Positioning Patterns (SuperGuard Dashboard)

## Overview
Patterns for achieving exact pixel-level positioning of UI elements during iterative development with real-time visual feedback.

---

## 1. Local Development Workflow (No Docker)

### Frontend
```bash
cd /home/thomas/SuperGuard/superguard-dashboard
npm run build
npx serve -s dist -l 3000
```

### Backend (API)
```bash
cd /home/thomas/SuperGuard/superguard-api
uvicorn app.main:app --host 0.0.0.0 --port 3001
```

### Deployment Per Change
```bash
# After each code change:
npm run build
pkill -f "npx serve"  # kill stale server
npx serve -s dist -l 3000 &
```

---

## 2. Absolute Pixel Positioning (React/CSS)

### Container Setup
```tsx
<form className="fixed left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 z-20 w-full max-w-md px-4 flex flex-col gap-6 translate-y-[40px]">
```

### Individual Cell - Absolute Pixels
```tsx
<motion.div
  style={{ 
    width: '180px',           // exact width in px
    marginLeft: '170px',      // exact left offset in px
    marginTop: '10px',        // exact vertical offset in px
    position: 'relative',
    display: 'flex',
    alignItems: 'center'
  }}
>
```

### Shift Element by Exact Pixels
```tsx
// Shift right 30px
marginLeft: '200px'  // was 170px

// Shift left 100px
transform: 'translateX(-100px)'

// Or via marginLeft (for positioned elements)
right: '-160px'  // 50px further left than -110px
```

---

## 3. Matrix-Style Input Styling

```tsx
<Input
  style={{
    background: 'rgba(127, 29, 29, 0.4)',
    border: 'none',
    boxShadow: 'none',
    fontSize: '1.5rem',                    // 50% larger
    color: '#00ff41',                      // Matrix green
    fontFamily: '"JetBrains Mono", "Fira Code", "Source Code Pro", monospace',
    textShadow: '0 0 10px #00ff41, 0 0 20px #00ff41',  // Glow
    letterSpacing: '0.1em',                // Terminal look
    paddingRight: '110px'                  // Space for toggle button
  }}
/>
```

---

## 4. Invisible Toggle Button Pattern

### 80x80px Button Positioned Outside Input
```tsx
<button
  type="button"
  onClick={togglePasswordVisibility}
  style={{
    position: 'absolute',
    right: '-160px',        // 160px from right edge of container
    top: '50%',
    transform: 'translateY(-50%)',  // Vertical center
    width: '80px',
    height: '80px',
    background: 'transparent',
    border: 'none',
    padding: '0',
    margin: '0',
    cursor: 'pointer',
    zIndex: 10
  }}
  aria-label="Toggle password visibility"
/>
```

### Password Input Type Toggle
```tsx
const [showPassword, setShowPassword] = useState(false);

<Input
  type={showPassword ? 'text' : 'password'}
  // ...
/>
```

---

## 5. Background Image Pattern

### Full-Screen Background (No Overlays)
```tsx
<div className="fixed inset-0">
  <img
    src="/onboarding-bg.jpg"
    alt=""
    className="w-full h-full object-cover fixed inset-0 -z-10"
  />
  {/* Interactive elements on top */}
</div>
```

### Image Location
- Place in `/public/onboarding-bg.jpg`
- Reference as `/onboarding-bg.jpg` in code

---

## 6. Iterative Refinement Commands

```bash
# Quick rebuild + restart
cd superguard-dashboard && npm run build && pkill -f "npx serve" && npx serve -s dist -l 3000 &

# Check running
curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/

# Check API
curl -s http://localhost:3001/api/v1/auth/login -X POST -H "Content-Type: application/json" -d '{"username":"admin","password":"BabaYaga#878"}'
```

---

## 7. Common Positioning Values Used

| Element | Width | MarginLeft | MarginTop | Notes |
|---------|-------|------------|-----------|-------|
| Username | 280px | calc(50% + 70px - 140px) | - | Centered with offset |
| Password | 180px | 170px | 10px | Absolute px |
| Toggle Btn | 80px | right: -160px | - | Outside field, v-centered |
| Register | Full | - | - | w-full |

---

## 8. Framer Motion Animation Presets

```tsx
// Staggered entrance
initial={{ opacity: 0, y: -20 }}
animate={{ opacity: 1, y: 0 }}
transition={{ duration: 0.4, delay: 0.1 }}  // 0.1, 0.2, 0.3 for 3 elements

// Button hover
whileHover={{ scale: 1.02 }}
whileTap={{ scale: 0.98 }}
```