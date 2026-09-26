# ox-alpha Audit Findings — 22 August 2026

## CRITICAL Findings (Phase 1 — do today)

### 1. WebSocket `/ws/{site_id}` — no token validation
- **Location:** `superguard-api/app/api/v1/endpoints/websocket.py:44`
- **Risk:** Anybody can connect, receive/live events
- **Fix:** Validate JWT from `websocket.query_params.get("token")` before `manager.connect()`. Close code 4401 on missing/invalid.
- **Status:** ✅ Fixed — JWT validation added, RSA keys generated

### 2. JWT fallback HS256 with default secret
- **Location:** `superguard-api/app/core/security.py:55`
- **Risk:** Tokens signed with `jwt_secret_key="change-me-in-production"` if no RSA keys
- **Fix:** Generate RSA key pair first (`openssl genrsa 2048`), remove HS256 fallback entirely, raise RuntimeError if keys missing
- **Status:** ✅ Fixed — Keys generated, fallback removed

### 3. Tuya local_key in plaintext in DB
- **Location:** `superguard.db`, `actuators` table, `config` JSON field
- **Risk:** Device credentials exposed if DB backed up or leaked
- **Fix:** Fernet encryption with `SG_ENC_KEY` from `.env`. Fields: `local_key`, `device_id`, `ip`, `password`.
- **Status:** ✅ Fixed — Encryption implemented, DB updated

### 4. Open registration + no RBAC
- **Location:** `superguard-api/app/api/v1/endpoints/auth.py:81 /register`
- **Risk:** Any user can register and control actuators/cameras
- **Fix:** First user = admin only; registration by admin invite only; add `require_role("admin")` for mutations
- **Status:** ❌ Not started (Phase 2)

## HIGH Findings (Phase 1 — do today)

### 5. CORS with 8080 origin
- **Location:** Previously `superguard-dashboard/.env` had `VITE_API_URL=http://localhost:8080`
- **Risk:** CORS blocks frontend on port 3000 from talking to API
- **Fix:** Frontend → API on 3001; CORS origins: `http://localhost:3000`, `http://127.0.0.1:3000`, `http://localhost:3001`, `http://127.0.0.1:3001`
- **Status:** ✅ Fixed

### 6. Encryption key not persisted
- **Location:** `SG_ENC_KEY` missing from `.env`
- **Risk:** New key generated on each restart; existing encrypted data becomes unreadable
- **Fix:** Generate key once with `Fernet.generate_key()`, set `SG_ENC_KEY=` in .env permanently
- **Status:** ✅ Fixed — Key generated and saved

## HIGH Findings (Phase 2 — do tomorrow)

### 7. 30+ dead shadcn/ui components in Dashboard
- **Location:** `superguard-dashboard/src/**`
- **Risk:** Unused code, bundle bloat, confusion
- **Fix:** Remove or archive; keep only active components

### 8. `alert()/confirm()` instead of toast
- **Location:** Multiple frontend files
- **Risk:** Poor UX, inconsistent design
- **Fix:** Replace with already-connected toast system

### 9. Hardcoded `ws://localhost:3001` in useSiteWebSocket
- **Location:** `superguard-dashboard/src/hooks/useWebSocket.ts`
- **Risk:** Port hardcoding, broken on different environments
- **Fix:** Use `VITE_WS_URL` from .env

### 10. Three API clients in frontend (api.ts 326 + api/client.ts 293 + api/auth.ts 24)
- **Location:** `superguard-dashboard/src/api/`
- **Risk:** Code duplication, maintenance burden
- **Fix:** Unified single API client

## MEDIUM Findings (Phase 2-3)

### 11. yolo11n.pt ×5 copies
- **Location:** Various project folders
- **Risk:** Wasted disk space, version confusion
- **Fix:** Keep one copy, git-tag extras as `legacy`

### 12. Empty `alembic/` and `tests/`
- **Location:** Project root
- **Risk:** No migration testing, no regression testing
- **Fix:** Generate alembic migrations; add pytest + httpx tests

## INFRASTRUCTURE (Phase 3)

### 13. In-memory WS ConnectionManager with workers=2
- **Risk:** Events lost between workers; some tabs don't receive alarms
- **Fix:** Redis pub/sub for cross-worker WS consistency

### 14. No rate-limiting on auth/mutation routes
- **Risk:** Brute-force, token spam
- **Fix:** slowapi decorator on relevant routes

### 15. 451 refresh tokens without rotation
- **Risk:** Revoked tokens still valid indefinitely
- **Fix:** DB table for revoked tokens + rotation logic

### 16. system_logs table has 0 records
- **Risk:** No audit trail, blind spots
- **Fix:** Populate via watchdog heartbeats; integrate into API error handling

### 17. MediaMTX not fully wired (WebRTC/HLS)
- **Risk:** Fallback to broken self-written MJPEG servers
- **Fix:** Complete MediaMTX integration; remove `mjpeg_stream_server.py` / `dual_stream_server.py`

### 18. Docker compose only conceptual
- **Risk:** No single-command full-stack startup
- **Fix:** `docker compose up -d` for api + redis + postgres + mediamtx + core

---
*Last updated: 2026-08-22. Phase 1 completed. Phase 2-3 pending.*