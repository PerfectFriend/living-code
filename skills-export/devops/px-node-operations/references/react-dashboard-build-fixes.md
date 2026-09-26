# React Dashboard Build Fixes (SuperGuard web-dashboard)

## Session: 2026-08-20 — Autonomous Evolution 50 Cycles

### Build Errors Fixed

#### 1. react-resizable-panels v4 API Change
**Error:** `Property 'PanelGroup' does not exist on type...` and `Property 'PanelResizeHandle' does not exist`

**Fix:** v4 uses `Group` and `Separator` instead:
```typescript
// BEFORE (v3)
import * as ResizablePrimitive from "react-resizable-panels";
<ResizablePrimitive.PanelGroup>
<ResizablePrimitive.PanelResizeHandle>

// AFTER (v4)
<ResizablePrimitive.Group>
<ResizablePrimitive.Separator>
```

File: `src/components/ui/resizable.tsx`

---

#### 2. react-day-picker Deprecated `table` className
**Error:** `Object literal may only specify known properties, and 'table' does not exist in type 'Partial<ClassNames>'`

**Fix:** Remove `table: "w-full border-collapse"` from classNames in Calendar component.

File: `src/components/ui/calendar.tsx`

---

#### 3. TypeScript baseUrl Deprecation (TS 6.0)
**Error:** `Option 'baseUrl' is deprecated and will stop functioning in TypeScript 7.0`

**Fix:** Add to `tsconfig.app.json`:
```json
{
  "compilerOptions": {
    "ignoreDeprecations": "6.0"
  }
}
```

---

#### 4. Unused Imports / Variables (noUnusedLocals/Parameters)
**Pattern:** Remove unused imports across all page components:
- `Dashboard.tsx`: removed `showSystemNotification`, `msg` parameter
- `Notifiers.tsx`: removed `useEffect`, `Send`, `MessageSquare`, `Settings`
- `Actuators.tsx`: removed `Table` imports, `handleEdit`, `handleDelete`, `deleteActuator`
- `CameraBindings.tsx`: removed unused `loading`, `error` state
- `CameraDetail.tsx`: removed unused `refetchCameras`
- `Cameras.tsx`: removed `CardDescription`, `CardHeader`, `CardTitle`
- `Sites.tsx`: removed `CardDescription`, `CardHeader`, `CardTitle`
- `Rules.tsx`: renamed `error` → `_error`
- `System.tsx`: removed `useState`, `useEffect`, `useCallback`, `versionLoading`

---

### i18n Additions

Added `sidebar` namespace to all 3 languages:
```json
"sidebar": {
  "dashboard": "Dashboard/Дашборд/Panel",
  "oxrana": "Security/ОХРАНА/Seguridad",
  "sites": "Sites/Объекты/Sitios",
  "cameras": "Cameras/Камеры/Cámaras",
  "detectors": "Detectors/Детекторы/Detectores",
  "actuators": "Actuators/Исполнители/Actuadores",
  "alarms": "Alarms/Тревоги/Alarmas",
  "notifiers": "Notifiers/Уведомители/Notificadores",
  "system": "System/Система/Sistema"
}
```

Added full translations for:
- `notifiers` (7 types: telegram, email, webhook, mqtt, pushover, signal, sms)
- `sites` (coordinates, actuators, detectors, activeAlarms)
- `detectors` (model, confidence, iou, frames, classes)
- `actuators` (config fields, status, commands)
- `alarms` (acknowledge dialog, refresh, error handling)

---

### New Routes Added in App.tsx
```typescript
<Route path="/sites/:siteId/detectors" element={<Detectors />} />
<Route path="/sites/:siteId/actuators" element={<Actuators />} />
<Route path="/sites/:siteId/alarms" element={<Alarms />} />
<Route path="/sites/:siteId/notifiers" element={<Notifiers />} />
```

---

### Verification
```bash
cd web-dashboard
pnpm build  # SUCCESS: 1999 modules transformed, all chunks generated
pnpm preview  # Serves dist/ on :4173
```

---

### Pending Backend Dependencies
- API endpoints `/api/v1/rules` **do not exist** — Rules page uses MOCK_RULES
- Backend must run on `:8080` for full functionality
- WebSocket endpoints: `/ws/system`, `/ws/alarms/all`