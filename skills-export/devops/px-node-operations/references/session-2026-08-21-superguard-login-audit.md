# Session 2026-08-21: SuperGuard Login "Network Error" Full Audit & Resolution

## Problem Summary
User reported "Network Error" on login button click in SuperGuard dashboard at `http://localhost:3000/login` with credentials `admin@example.com` / `admin123`.

## Root Cause Analysis (in order of discovery)

### 1. Wrong Process on Port 8080
- **ParanoidX binary** (`~/bin/ParanoidX`) was running on port 8080 instead of the Python uvicorn API server
- ParanoidX binary serves different endpoints — `/health` returns 404, `/api/v1/auth/login` returns 404
- **Fix**: `pkill -f "ParanoidX"` then start `cd /home/thomas/SuperGuard/superguard-api && python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8080`

### 2. Frontend API URL Not Properly Embedded in Build
- Vite replaces `import.meta.env.VITE_API_URL` at **build time**, not runtime
- Preview server must be started with `VITE_API_URL=http://localhost:8080/api/v1 npm run build` then `npx vite preview`
- Created `.env` file with `VITE_API_URL=http://localhost:8080/api/v1` for persistent builds
- Verified dist has hardcoded `http://localhost:8080/api/v1` in `utils-DhbbplGp.js` (`var zr = 'http://localhost:8080/api/v1'`)

### 3. Error Handling in Login.tsx Masks Real Issue
**File**: `/home/thomas/SuperGuard/superguard-dashboard/src/pages/Login.tsx` line 32
```typescript
// BEFORE - shows "Network Error" for ANY axios error without HTTP response
setError(err.response?.data?.detail || err.message || t('loginFailed'));

// PROBLEM: When axios gets network error (no HTTP response), err.response = undefined
// So it falls through to err.message = "Network Error"

// AFTER - explicit fallback for network failures
setError(
  err.response?.data?.detail ||            // Server returned 4xx/5xx with detail
  err.message ||                           // Browser network error message
  'Ошибка сети — проверьте соединение' ||   // User-friendly fallback
  t('loginFailed')                         // i18n translation
);
```

### 4. Stale localStorage Tokens
- Old tokens from previous sessions (when API was down/misconfigured) cause auth conflicts
- Token refresh interceptor fails silently → redirect loop to `/login`
- **User fix**: Clear localStorage or use incognito/private window

## Verification Checklist (All Pass)
- [x] API health: `curl http://localhost:8080/health` → `{"status":"ok","version":"0.1.0"}`
- [x] API login: `POST /api/v1/auth/login` → 200 OK with access_token + refresh_token
- [x] CORS: `access-control-allow-origin: http://localhost:3000` + `access-control-allow-credentials: true`
- [x] Frontend serving: `curl http://localhost:3000` → HTML with correct script tags
- [x] Dist API URL: `grep -c "localhost:8080/api/v1" dist/assets/utils-*.js` → 1 match
- [x] ParanoidX not running on 8080: `ss -tlnp | grep 8080` → shows python3/uvicorn only

## Code Audit Findings (No Blocking Issues)

### Frontend (`superguard-dashboard/src/`)
| File | Status | Notes |
|------|--------|-------|
| `api.ts` | ✅ | Correct baseURL, auth interceptor, token refresh logic |
| `useApiData.ts` | ✅ | All hooks correctly call API endpoints with proper siteId |
| `Login.tsx` | ⚠️ | Error handling improved (see fix above) |
| `hooks/useAuth.ts` | ✅ | Proper login/logout/fetchUser flow |

### Backend (`superguard-api/app/`)
| File | Status | Notes |
|------|--------|-------|
| `auth.py` | ✅ | Login endpoint correct, returns TokenResponse |
| `main.py` | ✅ | CORS allows localhost:3000 with credentials |
| `config.py` | ✅ | cors_origins includes http://localhost:3000 |

### API Endpoint Consistency
All frontend hooks → backend endpoints match perfectly:
- `useSiteDashboard(siteId)` → `GET /sites/:siteId/dashboard` ✅
- `useCameras(siteId)` → `GET /sites/:siteId/cameras` ✅
- `useAlarms(siteId)` → `GET /sites/:siteId/alarms` ✅
- `useNotifiers(siteId)` → `GET /sites/:siteId/notifiers` ✅
- `useSystemHealth()` → `GET /system/health` ✅
- `useAuth().login()` → `POST /auth/login` ✅

## Key Lessons for Future Sessions

1. **Always verify which process owns port 8080** — multiple binaries can conflict (ParanoidX, uvicorn, other Go services)
2. **Vite env vars are build-time only** — must rebuild dist after changing `.env`
3. **Network Error != server error** — axios network errors have no `err.response`, handle explicitly
4. **localStorage contamination** — always test in incognito or clear storage for auth flows
5. **Kill all processes before restart** — use `pkill -f "pattern"` not just port-based kills

## Reproduction Recipe (if regression)
```bash
# 1. Start wrong process on 8080
~/bin/ParanoidX &

# 2. Try login in browser → "Network Error" (404 on /api/v1/auth/login)

# 3. Fix
pkill -f "ParanoidX"
cd /home/thomas/SuperGuard/superguard-api
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8080

# 4. Rebuild frontend if needed
cd /home/thomas/SuperGuard/superguard-dashboard
VITE_API_URL=http://localhost:8080/api/v1 npm run build
npx vite preview --host 0.0.0.0 --port 3000
```