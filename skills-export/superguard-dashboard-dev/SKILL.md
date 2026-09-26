---
name: superguard-dashboard-dev
description: "SuperGuard dashboard dev: WS alarms, API, TS builds."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata.hermes:
  tags: ["frontend", "superguard", "dashboard", "websocket", "alarms"]
  related_skills: []
---

## Description
Skill for developing and maintaining the SuperGuard dashboard (Oxrana) and its API integration. Covers real-time alarm WebSocket handling, equipment health updates, TypeScript build integrity, and code documentation.

## When to use
When implementing new UI features in the Oxrana map, fixing API endpoints, adding real-time event handling, or ensuring the dashboard builds without TypeScript errors.

## Step-by-step workflow

### 1. Prepare API token access for WebSocket
- Ensure the frontend can retrieve the JWT token.
- Preferred: read directly from `localStorage.getItem('auth_token')` inside the effect to avoid exposing private class members.
- If using `ApiService`, confirm a public `getToken()` method exists.

### 2. Add WebSocket alarm subscription in `Oxrana.tsx`
- Import necessary React hooks: `useEffect`, `useRef`, `useState`.
- Add state:
  ```ts
  const [alarmTriggeredSites, setAlarmTriggeredSites] = useState<Set<string>>(new Set());
  const wsRef = useRef<Map<string, WebSocket>>(new Map());
  ```
- Add a `useEffect` that runs when `sites` or token changes:
  - For each active site with coordinates, create a WebSocket to `${import.meta.env.VITE_API_URL || 'http://localhost:3001/api/v1'}/ws/${site.id}?token=${token}`.
  - On `onmessage`, parse JSON:
    - If `type === 'alarm.triggered'`, add `payload.site_id` to the set.
    - If `type === 'alarm.resolved'` or `'alarm.acknowledged'`, remove the site ID.
  - On `onclose`/`onerror`, log appropriately.
  - Return cleanup function to close all sockets and clear the map.
- Pass `alarmTriggeredSites` as a prop to `<SiteMap>`.

### 3. Update `SiteMap` prop types and alarm logic
- In `SiteMap` interface, add optional `alarmTriggeredSites?: Set<string>`.
- Destructure the prop in the component.
- Modify the `hasAlarms` condition inside `validSites.forEach`:
  ```ts
  const hasAlarms = site.active_alarms > 0 || (alarmTriggeredSites?.has(site.id) ?? false);
  ```
- This ensures pins turn red immediately when a WebSocket alarm event arrives.

### 4. Fix common API service issues (`src/api/api.ts`)
- **Duplicate method definitions**: Ensure `getToken()` appears only once.
- **Extra closing braces**: After the interceptor setup, do not leave an orphan `    }` that prematurely closes the constructor.
- Example correct structure:
  ```ts
  // Response interceptor for token refresh
  this.client.interceptors.response.use(
    (response) => response,
    async (error: AxiosError) => {
      // ... error handling ...
    }
  );

  /** Get the current auth token */
  public getToken(): string | null {
    return this.token;
  }
  ```
- Run `npm run build` to verify no TS errors after edits.

### 5. Verify API endpoints
- Confirm `GET /sites/{id}/equipment/health` returns:
  ```json
  {
    "site_id": "...",
    "total": number,
    "online": number,
    "offline": number,
    "devices": [{ site_id, device_id, device_type, name, is_online, last_seen }, ...]
  }
  ```
- Confirm `POST /sites/{id}/equipment/test` performs real equipment tests and writes results to DB.
- Ensure detector online logic: `is_online = is_enabled && site_has_online_camera`.

### 6. Build and test
- Run `npm run build` (or `npm run dev` for development).
- Check console for WebSocket connection logs.
- Simulate an alarm (via backend test endpoint or manual DB insert) and verify the corresponding map pin turns red without page reload.
- Confirm alarm resolution reverts pin color.

### 7. Commit changes
- Add clear commit messages describing the feature (e.g., "feat: add real-time alarm WS to Oxrana map").
- Push to remote.

## Pitfalls and how to avoid them
- **Memory leaks from open WebSockets**: Always close sockets in the cleanup function of the effect; track them in a ref Map.
- **Using private class members**: Do not access `apiClient.token` if it's private; use a public getter or `localStorage`.
- **Duplicate function definitions**: After editing `api.ts`, search for duplicate `getToken` or interceptor blocks; remove extras.
- **Missing token handling**: If token is null (e.g., before login), skip WS creation and retry after token is available (effect re-runs on token change).
- **Stale intervals**: When using `setInterval` for health polling, always clear it in the cleanup function.
- **Incorrect alarm state mapping**: Ensure both `site.active_alarms` (from REST) and WebSocket-triggered alarms are considered for pin color.

## References
- WebSocket endpoint implementation: `/superguard-api/app/api/v1/endpoints/websocket.ts`
- Equipment health logic: `/superguard-api/app/api/v1/endpoints/sites.py` (functions `get_equipment_health` and `test_site_equipment`)
- WebSocket alarm event format: `references/websocket-alarm-format.md`
- Example of clean API service: review `src/api/api.ts` after applying this skill.

## Version
Initial version: captures patterns from P0.2 WS geozone implementation and P0.1/P0.3 fixes.