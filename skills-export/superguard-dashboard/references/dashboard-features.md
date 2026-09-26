# SuperGuard Dashboard Features Reference

## Feature List
- **Sidebar**: Collapsible navigation with icons and labels, first item 🛡️ ОХРАНА (Guard Map).
- **Geolocation Acquisition**: Button 📍 Получить геолокацию uses browser API; on denial sets 0,0.
- **Map Picker**: Button 🗺️ Выбрать на карте opens Leaflet OSM map; click sets pin; map reopens centered on pin at max zoom.
- **Guard Map Page**: Fullscreen toggle, sound mute toggle, screen flashes red (alarm) or yellow (fault) when sound muted, site markers by status (green OK, orange fault, red alarm) with pulse animation.
- **Actuators Management**: Dropdown of types (Tuya, Sonoff, Shelly, Tasmota, GPIO, MQTT, HTTP), JSON config, real‑time test command, ON/OFF buttons.
- **Timezone Selection**: IANA timezone list (500+ zones) in site form.
- **Sound Upload**: System Settings → Звуки to upload alarm/fault audio files, stored in localStorage.
- **Responsive Design**: Works on desktop; sidebar collapses to icon-only mode.
- **Internationalization**: English, Russian, Spanish via i18n.ts.
- **Toast Notifications**: Success/error/info/warning with auto‑dismiss.
- **Build**: Vite + TypeScript, zero errors, bundle ~448KB gzipped.

## API Contracts (backend)
- `POST /api/v1/auth/login` – returns access_token, refresh_token.
- `GET /api/v1/sites` – list sites.
- `POST /api/v1/sites` – create site.
- `GET /api/v1/sites/{id}` – get site.
- `PUT /api/v1/sites/{id}` – update site.
- `DELETE /api/v1/sites/{id}` – delete site.
- Similar endpoints for cameras, detectors, actuators, alarms, notifiers, system.
- WebSocket (optional) for live updates – not implemented in dashboard.

## Implementation Details
- React 18, TypeScript 5, Vite 5.
- State management via React hooks (useState, useEffect, useCallback).
- Routing via react-router-dom v6.
- Maps via react-leaflet v4 + Leaflet 1.9.
- UI built with custom CSS (CSS variables for dark theme).
- Forms use controlled components.
- Modals built inline; no external UI library.
- Audio playback via HTMLAudioElement.
- Fullscreen via Document.fullscreen API.
- Geolocation via Navigator.geolocation.

## Known Limitations
- No refresh token flow implemented (access token short‑lived).
- No persistent storage of user preferences beyond localStorage (sound, map view, locale).
- No unit or integration tests (manual verification only).
- No loading skeleton for async data (simple spinner).
- No error boundaries.