# Rules CRUD API + WebSocket Integration

## Work Completed

### 1. Rules API Backend
Created `/api/v1/sites/{site_id}/rules` endpoints in `superguard-api/app/api/v1/endpoints/rules.py`:
- `GET` - list rules for site
- `POST` - create rule (validates camera/detector/actuator belong to site)
- `PATCH` - update rule
- `DELETE` - delete rule

Added `Rule` model to `app/models/models.py` with:
- site_id, camera_id, detector_id (optional), actuator_id
- action: 'on'|'off'|'toggle'
- cooldown_seconds, is_enabled
- Proper indexes for performance

### 2. Frontend Integration
Updated `superguard-dashboard/src/pages/Rules.tsx`:
- Removed `MOCK_RULES` array
- Uses `useRules` hook from `useApiData.ts`
- Real CRUD via API calls
- Form validation (requires camera + actuator, detector optional)

### 3. Detector Test API
Added two endpoints in `app/api/v1/endpoints/detectors.py`:
- `POST /sites/{site_id}/detectors/{detector_id}/test?camera_id=...`
- `POST /detectors/{detector_id}/test/{camera_id}`
Both run `DetectionEngine.test_detector_on_camera()` returning detections, frame shape, inference time

### 4. WebSocket Frontend Hooks
Updated `superguard-dashboard/src/hooks/useWebSocket.ts` to match backend `/ws/{site_id}` endpoint:
- Event types: `alarm.triggered`, `alarm.acknowledged`, `alarm.resolved`, `camera.status`, `actuator.status`, `detection.stats`, `system.health`
- Specialized hooks: `useAlarmWebSocket`, `useCameraWebSocket`, `useActuatorWebSocket`, `useDetectionWebSocket`, `useSiteWebSocket`, `useSystemWebSocket`
- Re-exported from `useApiData.ts` for easy import

## Files Modified
- `superguard-api/app/api/v1/endpoints/rules.py` (new)
- `superguard-api/app/api/v1/endpoints/detectors.py` (extended)
- `superguard-api/app/api/v1/__init__.py` (added rules router)
- `superguard-api/app/models/models.py` (added Rule, ActuatorBinding models)
- `superguard-api/app/schemas/schemas.py` (added Rule schemas)
- `superguard-api/app/schemas/__init__.py` (exports)
- `superguard-dashboard/src/api/api.ts` (added rules + detector test methods)
- `superguard-dashboard/src/hooks/useApiData.ts` (added useRules + WS hooks)
- `superguard-dashboard/src/hooks/useWebSocket.ts` (backend-compatible event types)
- `superguard-dashboard/src/pages/Rules.tsx` (real API integration)