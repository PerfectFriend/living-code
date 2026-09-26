# Onboarding & Login Page Patterns (Cyberpunk + Van Gogh + Gaudi)

## Overview
Patterns for building visually rich onboarding and login pages with animated backgrounds, glassmorphic forms, and interactive mapping cells.

---

## 1. Onboarding Page (`/onboarding`)

### Structure — **PURE BACKGROUND ONLY**
- **Full-screen image background** — User's artwork as background (`/public/onboarding-bg.jpg`), **nothing on top**
- **Image already contains** drawn login/password fields + "Invite Registration" text — **do not overlay anything**
- **Right side** — 3 stacked semi-transparent red mapping cells (only interactive elements)
- **Bottom center** — "Show Login Form" button → slides up login form

### Implementation — Clean Background Pattern
```tsx
// PURE BACKGROUND - no overlay elements, no double image, no text on top
<div className="fixed inset-0">
  {/* Background image only */}
  <div className="absolute inset-0 -z-10">
    <img
      src="/onboarding-bg.jpg"
      alt=""
      className="w-full h-full object-cover"
      style={{ filter: 'brightness(0.35) contrast(1.1) saturate(1.05)' }}
    />
    {/* Subtle vignette only */}
    <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_50%,rgba(0,0,0,0.6)_100%)]?" />
  </div>

  {/* RIGHT SIDE - Three semi-transparent red mapping cells */}
  <div className="fixed right-8 top-1/2 -translate-y-1/2 z-20 flex flex-col gap-4">
    {cells.map((cell) => (
      <MappingCellComponent key={cell.id} cell={cell} ... />
    ))}
  </div>

  {/* LOGIN FORM - slides from bottom when triggered */}
  <AnimatePresence>
    {showLoginForm && (
      <motion.div
        initial={{ opacity: 0, y: 100 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: 100 }}
        className="fixed bottom-0 left-1/2 -translate-x-1/2 z-30 w-full max-w-md px-4 pb-8"
      >
        <motion.div className="bg-black/60 backdrop-blur-xl border border-white/10 rounded-2xl p-6">
          {/* Login form content */}
        </motion.div>
      </motion.div>
    )}
  </AnimatePresence>

  {/* SHOW LOGIN BUTTON - bottom center */}
  {!showLoginForm && (
    <motion.button
      onClick={() => setShowLoginForm(true)}
      className="fixed bottom-8 left-1/2 -translate-x-1/2 z-20 px-6 py-3 bg-black/40 backdrop-blur-xl border border-white/10 rounded-full text-white/70"
    >
      <Sparkles className="w-4 h-4 inline mr-2 text-red-400" />
      Show Login Form
    </motion.button>
  )}
</div>

// Route registration (public, no ProtectedRoute)
<Route path="/onboarding" element={<Onboarding />} />
<Route path="/login" element={<Login />} />
```

### Mapping Cells Component
- **3 cells** stacked vertically with gap-4
- **Semi-transparent red**: `rgba(239, 68, 68, 0.6)` base
- **Number badge**: 1, 2, 3 with gradient background + pulse animation when active
- **Expandable**: Click cell → expands with input field + color picker (6 presets)
- **Active glow**: Animated box-shadow pulse when selected
- **Copy button**: Appears on hover when value exists
- **Color picker**: 6 red/purple/orange presets, updates cell background

```tsx
interface MappingCell {
  id: number;
  label: string;
  value: string;
  color: string;
}

const defaultCells: MappingCell[] = [
  { id: 1, label: 'Mapping Cell 1', value: '', color: 'rgba(239, 68, 68, 0.6)' },
  { id: 2, label: 'Mapping Cell 2', value: '', color: 'rgba(239, 68, 68, 0.6)' },
  { id: 3, label: 'Mapping Cell 3', value: '', color: 'rgba(239, 68, 68, 0.6)' },
];
```

---

## 2. Cyberpunk + Van Gogh + Gaudi Login Page (`/login`)

### Visual Style
| Element | Style |
|---------|-------|
| **Background** | Canvas WebGL: 120 particles + 8 Van Gogh orbs + 12 Gaudi organic waves |
| **Title** | Gradient text + scanline mask + brush-stroke subtitle + Gaudi arched divider |
| **Card** | **Circular** glassmorphic card with animated gradient border |

### Canvas Background Layers
```tsx
// 1. Particles (cyberpunk grid)
120 particles with connections (dist < 120px), wrap-around, pulsing alpha

// 2. Van Gogh Orbs (swirling brush strokes)
8 radial gradients with internal swirling lines, orbital motion

// 3. Gaudi Lines (organic waves)
12 quadratic bezier curves with sine-wave vertical oscillation

// 4. Effects
Scanlines (4px), vignette, subtle trail (rgba(8,6,16,0.15))
```

### Circular Login Card
```tsx
// Glassmorphic circle
className="w-80 h-80 md:w-96 md:h-96 rounded-full 
  bg-gradient-to-br from-white/5 via-white/3 to-white/5 
  backdrop-blur-2xl border border-white/10
  shadow-[0_0_60px_rgba(168,85,247,0.15),0_0_120px_rgba(236,72,153,0.1),inset_0_1px_0_rgba(255,255,255,0.1)]"

// Animated SVG border (Gaudi organic shape)
<path d="M192 8 C280 8 370 50 376 192 C382 334 334 376 192 376 C50 376 8 334 8 192 C2 50 50 8 192 8 Z"
      stroke="url(#borderGradient)" strokeWidth="1.5" filter="url(#glow)" />
```

### Animations (Framer Motion)
- **Staggered entrance**: Title (0.8s) → Badges (0.6s, delay 0.2) → Card (0.6s, delay 0.3) → Fields (0.4s, delays 0.5-0.7) → Button (0.4s, delay 0.7)
- **Hover/tap**: Button scale 1.02, shine sweep, tap scale 0.98
- **Input focus**: Glow rings (purple for email, pink for password)
- **Loading**: Progress bar with gradient

---

## 3. Sound Priority System (Oxrana Page)

### Priority Hierarchy
```
ALARM (red pin)     > WARNING (yellow pin) > RADIO = ALL_CLEAR (green pin)
```

### State Machine
```tsx
type SoundState = 'idle' | 'alarm' | 'warning' | 'radio';

useEffect(() => {
  const hasAlarms = sites.some(s => s.active_alarms > 0);
  const hasWarnings = sites.some(s => s.equipment_online < s.equipment_total && s.active_alarms === 0);
  const allClear = sites.every(s => s.equipment_online === s.equipment_total && s.active_alarms === 0);

  let newState: SoundState = 'idle';
  if (hasAlarms) newState = 'alarm';
  else if (hasWarnings) newState = 'warning';
  else if (allClear) newState = 'radio'; // Radio IS the all-clear state

  if (newState !== soundState) {
    // Stop ALL previous sounds
    alarmSoundRef.current?.pause();
    warningSoundRef.current?.pause();
    allClearSoundRef.current?.pause();
    radioRef.current?.pause();

    // Play based on priority
    if (newState === 'alarm') alarmSoundRef.current?.play();
    else if (newState === 'warning') warningSoundRef.current?.play();
    else if (newState === 'radio') {
      // 1. Play all_clear.mp3 ONCE as transition
      if (!radioStartedRef.current) { allClearSoundRef.current?.play(); radioStartedRef.current = true; }
      // 2. Start radio stream (continuous)
      if (radioRef.current && radioPlaying) radioRef.current.play();
    }
    setSoundState(newState);
  }
}, [sites, isFullscreen, soundState, radioPlaying]);
```

### Transitions
```
ALARM → RADIO:   stop alarm → play all_clear.mp3 (once) → start radio stream
WARNING → RADIO: stop warning → play all_clear.mp3 (once) → start radio stream
RADIO → ALARM:   stop radio → play alarm.mp3 (loop)
RADIO → WARNING: stop radio → play warning.mp3 (loop)
```

---

## 4. Sounds & Radio Tab (System Page)

### Radio Configuration
- **15+ DI.FM/SomaFM presets** (Groove Salad, Drone Zone, Space Station Soma, etc.)
- **Custom URL** field
- **Enable toggle** — only plays when all sites green (no alarms, no warnings)
- **Volume slider** (0-1)

### Sound Uploads (3 MP3 slots)
| Slot | Trigger | Color |
|------|---------|-------|
| Alarm Sound | Perimeter alarm (red pin) | Red |
| Warning Sound | Equipment offline (yellow pin) | Yellow |
| All Clear Sound | Transition to all green | Green |

### API Endpoints
```
GET  /api/v1/sounds/config
POST /api/v1/sounds/radio
GET  /api/v1/sounds/alarm
GET  /api/v1/sounds/warning
GET  /api/v1/sounds/all-clear
POST /api/v1/sounds/alarm/upload
POST /api/v1/sounds/warning/upload
POST /api/v1/sounds/all-clear/upload
DELETE /api/v1/sounds/alarm
DELETE /api/v1/sounds/warning
DELETE /api/v1/sounds/all-clear
GET  /api/v1/sounds/radio/channels
```

---

## 5. Oxrana Map Page

### Features
- **Full-width OpenStreetMap** (CartoDB Positron tiles)
- **Site pins** with color coding: Green (all online), Yellow (offline), Red (alarm)
- **Fullscreen button** (Maximize2/Minimize2)
- **Radio toggle** in fullscreen mode
- **Real-time polling** every 30 seconds
- **Click pin** → selects site

### Pin Logic
```tsx
const getPinColor = (site) => {
  if (site.active_alarms > 0) return 'red';
  if (site.equipment_online < site.equipment_total) return 'yellow';
  return 'green';
};
```

---

## 6. Key Dependencies Added
```bash
npm install framer-motion  # Animations
npm install leaflet react-leaflet  # Map (already present)
```

---

## 7. Locale Keys (RU/EN)

```json
"onboarding": {
  "title": "SuperGuard Onboarding",
  "subtitle": "Configure your security perimeter mapping",
  "inviteRegistration": "Invite Registration",
  "value": "Value",
  "color": "Color",
  "saveMapping": "Save Mapping Configuration",
  "showLogin": "Show Login Form",
  "hideLogin": "Hide Login Form",
  "loginTitle": "System Access",
  "loginSubtitle": "Enter credentials to proceed",
  "defaultCredentials": "Default credentials:",
  "shield": "Perimeter",
  "instant": "Real-time",
  "ai": "AI Detection",
  "terminal": "Terminal"
}
```

---

## 8. Common Pitfalls & Fixes

| Issue | Fix |
|-------|-----|
| `motion.button` unclosed | Must close with `</motion.button>` not `</motion.div>` |
| `useRef<number>()` type error | Use `useRef<number \| null>(null)` |
| `style jsx global` not valid in Vite | Use `<style dangerouslySetInnerHTML={{ __html: \`...\` }} />` |
| `t` not found in child component | Pass `t` function as prop: `<Component t={t} />` |
| Image not loading in public/ | Copy to `/public/onboarding-bg.jpg`, reference as `/onboarding-bg.jpg` |
| Framer Motion animations not running | Ensure `initial`/`animate` props on motion components |

---

## 9. File Structure
```
src/
├── pages/
│   ├── Onboarding.tsx      # Onboarding with image + mapping cells
│   ├── Login.tsx           # Cyberpunk circular login
│   ├── Oxrana.tsx          # Map with sound priority
│   └── System.tsx          # Sounds & Radio tab
├── locales/
│   ├── ru.json             # RU translations (added onboarding keys)
│   └── en.json             # EN translations (added onboarding keys)
└── public/
    └── onboarding-bg.jpg   # User's onboarding artwork
```