---
name: superguard-dashboard
description: Use when working on SuperGuard dashboard (React/Vite/TS).
trigger: User needs to build, modify, or troubleshoot the SuperGuard dashboard.
version: 1.0
author: Hermes Agent
---

# SuperGuard Dashboard Development Skill

## Overview
This skill covers the workflow for building, modifying, and troubleshooting the SuperGuard web dashboard located at `/home/thomas/SuperGuard/web-dashboard`. The dashboard is a React/TypeScript application built with Vite, using Leaflet for maps, and communicates with a FastAPI backend on port 8080.

## Prerequisites
- Node.js >= 18
- npm or yarn
- Python 3.9+ for backend (if running locally)
- Git

## Setup
1. Clone the repository (if not already):
   ```bash
   git clone <repository-url> SuperGuard
   cd SuperGuard
   ```
2. Install frontend dependencies:
   ```bash
   cd web-dashboard
   npm install
   ```
3. Ensure the backend API is running:
   ```bash
   cd ../superguard-api
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8080 &
   ```
   Verify health: `curl -s http://localhost:8080/api/v1/system/health` should return `{"status":"healthy"}`.

## Development Workflow
### 1. Building the Dashboard
Run the production build to catch TypeScript and bundling errors:
```bash
cd web-dashboard
npm run build
```
- Expected output: `✓ built in XXms` with no errors.
- Build artifacts appear in `dist/` directory.
- If errors occur, fix them before proceeding.

### 2. Running in Development Mode
```bash
npm run dev -- --host 0.0.0.0 --port 5173
```
- The app will be available at `http://localhost:5173`.
- Hot module replacement enables fast iteration.

### 3. Key Features Implementation

#### Geolocation (Site Form)
- Use `navigator.geolocation.getCurrentPosition`.
- On success: set latitude/longitude fields (6 decimal places).
- On denial or error: set values to `0,0` and show warning toast.
- Reference: `SiteForm.handleGeolocation` in `src/App.tsx`.

#### Map Picker (Site Form)
- Button 🗺️ **Выбрать на карте** opens a modal with Leaflet map.
- Map centers on last known coordinates or default (Moscow).
- User clicks on map → coordinates saved, map closes.
- On reopening, map centers on saved pin at max zoom (18).
- Components: `LocationPickerMap`, `useMapEvents`, `useMap` from `react-leaflet`.
- Reference: `LocationPickerMap` and `SiteForm.handleMapPick`.

#### Sidebar
- First nav item: `{ to: '/guard-map', icon: '🛡️', labelKey: 'nav.guard_map' }`.
- Collapsible toggle button (`▶`/`◀`) changes width from 260px to 80px.
- When collapsed, only icons are shown (`nav-label` hidden).
- Reference: `Sidebar` component and associated CSS (`.sidebar.collapsed`).

#### Actuators Page
- Type dropdown includes: `Tuya`, `Sonoff`, `Shelly`, `Tasmota`, `GPIO`, `MQTT`, `HTTP`.
- Config field accepts JSON for advanced settings (device_id, local_key, etc.).
- Real‑time test via `actuators.test(siteId, id)` returns device status.
- Inline ON/OFF buttons send commands via `actuators.command`.
- Reference: `ActuatorsPage` component.

#### Onboarding Screen – Invisible Password Toggle
- **80×80px button** centered vertically right of password field (`right: -110px`, `top: 50%`, `transform: translateY(-50%)`)
- Toggles input type between `password` ↔ `text` via `showPassword` state
- Input gets `paddingRight: '110px'` so text doesn't overlap button
- State persists across re-renders
- Reference: `Onboarding.tsx` `togglePasswordVisibility` function

#### Onboarding Screen – Three Red-Field Login
- Three semi-transparent red background input fields (username, password, register)
- No text labels, no borders, no overlays on fields themselves
- Spacing and positioning controlled via `marginLeft`, `marginTop`, `transform: translateX/translateY`
- Widths set in absolute pixels (not percentages)
- Live-reload required after each build change (`Ctrl+Shift+R` to bypass Service Worker cache)
- Deployed via `npx serve -s dist -l 3000`

#### Guard Map Page (ОХРАНА)
- Fullscreen button toggles browser fullscreen API.
- Sound mute button (🔇/🔊) stores preference in `localStorage`.
- When sound muted:
  - Screen flashes red if any site has `active_alarms > 0`.
  - Screen flashes yellow if any site has camera/actuator mismatch (fault) and no alarms.
- Flash implemented via `document.body.classList.add('screen-flash-red')` etc.
- Sound playback:
  - Alarm and fault audio loaded from `localStorage` (set via System Settings → Sound upload).
  - Audio elements loop when condition met.
- Site markers: `CircleMarker` with color based on status:
  - Green (`#44cc44`) – OK.
  - Orange (`#ffaa00`) – Fault.
  - Red (`#ff2222`) – Alarm.
- Markers pulse via CSS animation `pulse-marker`.
- Reference: `GuardMapPage` component and CSS.

#### System Settings – Sound Upload
- File inputs accept `audio/*`.
- On select, read as Data URL and store in `localStorage` (`alarmSound`, `faultSound`).
- Toast shows success on load.
- Reference: `SystemPage` component.

#### Timezone Selection
- Uses IANA timezones list (fallback hardcoded list if `Intl.supportedValuesOf` unavailable).
- Populated in `<select>` for site form.
- Reference: `IANA_TIMEZONES` constant and `SiteForm` timezone field.

#### Styling & Theme
- Dark theme defined in `src/App.css` with CSS variables:
  - `--bg-primary`, `--bg-secondary`, `--bg-tertiary`
  - `--text-primary`, `--text-secondary`, `--text-muted`
  - `--primary`, `--success`, `--warning`, `--error`, `--info`
- Border radius: `var(--radius)` (8px).
- Transitions: `var(--transition)` (0.2s ease).
- Card components, buttons, inputs, selects follow this theme.
- Pulse marker animation defined in CSS.
- Screen flash animations: `flashRed` and `flashYellow`.
- Reference: `src/App.css`.

## Testing & Quality Assurance
- Run `npm run build` and verify zero TypeScript errors.
- Check bundle size: ~448 KB gzipped JS is acceptable.
- Verify API health before frontend tests.
- Manual test checklist:
  1. Login with test credentials.
  2. Add a site using geolocation and map picker.
  3. View site on Guard Map, verify marker color.
  4. Toggle fullscreen and sound mute.
  5. Add actuators of each type, test ON/OFF and test commands.
  6. Upload alarm/fault sounds in System Settings.
  7. Simulate alarm/fault via backend or manually set flags to see screen flash.
  8. Logout and verify token cleared.

## Backup and Recovery
Before making major changes, create a backup:
```bash
cd /home/thomas/SuperGuard
zip -r backup_$(date +%Y%m%d_%H%M%S).zip SuperGuard -x "SuperGuard/node_modules/*" "SuperGuard/web-dashboard/dist/*" "SuperGuard/.git/*"
```
Store backups in a safe location (e.g., external drive or cloud).

## Troubleshooting
- **Build fails**: Read error output, fix TypeScript or missing imports.
- **API not reachable**: Ensure backend process is running on port 8080 (`lsof -i:8080`).
- **Map not showing**: Verify Leaflet CSS is imported (implicit via `react-leaflet`).
- **Geolocation denied**: Browser may block if not on HTTPS; localhost is allowed.
- **Sound not playing**: Check file format and that audio element is not paused.
- **Sidebar not collapsing**: Ensure CSS not overridden; check for `sidebar.collapsed` class.

## References
- `references/dashboard-features.md` – detailed feature checklist and API contracts.
- `templates/site-form-example.json` – example site payload.
- `scripts/backup-to-usb.sh` – backup script used in project.
+ - `references/superguard-24-7-setup.md` – systemd service setup for always-on operation
+ - `references/superguard-badge-colors.md` – online/offline indicator color logic
+ - `references/superguard-test-logic.md` – actuator test success/fail condition detection

---