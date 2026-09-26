# SuperGuard Autonomous Evolution Session — 22 August 2026

## Session Summary
Complete autonomous evolution of SuperGuard AI Surveillance stack from SQLite/thread-based to PostgreSQL/Redis/async architecture. All Phase 1-4 objectives achieved.

## Key Achievements

### Phase 1 — Security Critical (COMPLETED)
- **WebSocket JWT Auth**: `/ws/{site_id}?token=...` validates JWT before connection (code 4401 on failure)
- **RSA Keys**: Generated `keys/private.pem` + `keys/public.pem`, HS256 fallback removed entirely
- **Fernet Encryption**: Actuator config (local_key, device_id, ip, password) encrypted at rest, decrypted on read
- **Invite-only Registration**: Registration requires admin-created invite token
- **RBAC**: Superuser + site-based roles (ADMIN/OPERATOR/VIEWER) with `require_admin_with_db` dependency
- **Audit Logging**: All auth events (login, register, invite_create/revoke) logged to `audit_logs` table
- **Admin Endpoints**: `/admin/invites` (CRUD), `/admin/audit` (filtered pagination)

### Phase 2 — Code Hygiene (COMPLETED)
- Removed 19 legacy folders: `--version/`, `-c/`, `-m/`, `web-dashboard*`, `superguard_light*`, `superguard-flutter/`, `superguard-core/`, `superguard/`
- Git repo initialized on flash drive: `/run/media/thomas/1c23f291-16dd-4af8-a9a9-0460511e75dd/SuperGuard.git`
- Initial commit + push to flash drive remote

### Phase 3 — Dashboard Admin UI (COMPLETED)
- **System Page**: Two new admin-only tabs
  - **Invite Tokens**: Table + CreateInviteDialog (role, max_uses, expires_days) + revoke button
  - **Audit Log**: Paginated table with filters (time, user, action, resource)
- **CreateInviteDialog**: Form validation, role select, optional expiry days

### Phase 4 — Infrastructure (COMPLETED)
- **PostgreSQL**: Installed, DB `superguard`, user `superguard`, full schema privileges
- **Redis**: Installed, pub/sub channel `superguard:ws` for cross-worker WebSocket broadcasting
- **Alembic**: Initialized with sync URL (`postgresql+psycopg2://`), initial migration `ec0683c58ac7` applied (29 tables)
- **Database Pool Fix**: `pool_pre_ping=False`, `pool_size=5`, `max_overflow=10` — resolves asyncpg event loop conflicts
- **DetectionEngine Async Fix**: Moved from background thread (`threading.Thread` + `loop.run_until_complete`) to native asyncio task (`asyncio.create_task` + `await asyncio.sleep`) — fixes "Future attached to different loop" RuntimeError
- **Database Pool Reduced**: From 10/20 to 5/10 to prevent connection exhaustion

## Critical Technical Fixes

### 1. Database Pool Configuration (`app/core/database.py`)
```python
engine = create_async_engine(
    settings.database_url_async,
    echo=settings.debug,
    pool_pre_ping=False,  # CRITICAL: True causes asyncpg event loop conflicts
    pool_size=5,
    max_overflow=10,
    poolclass=None,
)
```
**Why**: `pool_pre_ping=True` triggers connection ping in wrong event loop when used with asyncpg + multiple workers.

### 2. DetectionEngine Async Refactor (`app/services/detection_engine.py`)
```python
# BEFORE: Background thread with own event loop
def _run_loop(self):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    while self._running:
        loop.run_until_complete(self._process_all_cameras())
        time.sleep(self.detect_every)
    loop.close()

# AFTER: Native asyncio task in main event loop
async def _run_loop_async(self):
    while self._running:
        try:
            await self._process_all_cameras()
        except Exception as e:
            print(f"[DetectionEngine] Loop error: {e}")
        await asyncio.sleep(self.detect_every)
```

**Why**: Background thread creates separate event loop; when `_process_all_cameras()` uses `get_db()` (which uses the main app's engine), the connection ping runs in wrong loop → "Future attached to different loop" RuntimeError.

### 3. Alembic Sync Migration (`alembic/env.py`)
```python
def run_migrations_online():
    from sqlalchemy import create_engine
    url = config.get_main_option("sqlalchemy.url")
    sync_url = url.replace("postgresql+asyncpg://", "postgresql+psycopg2://")
    connectable = create_engine(sync_url, poolclass=pool.NullPool)
    # ... rest uses sync connection
```
**Why**: Alembic doesn't support async engines; must use sync driver (psycopg2) for migrations.

### 4. Fernet Encryption for Actuator Config (`app/core/encryption.py`)
```python
class ActuatorEncryption:
    def __init__(self):
        key = settings.encryption_key or Fernet.generate_key().decode()
        self._fernet = Fernet(key.encode())
    
    def encrypt_dict(self, config: dict, fields=['local_key','password','device_id','ip']) -> dict:
        # Encrypts sensitive fields before DB write
    
    def decrypt_dict(self, config: dict, fields=['local_key','password','device_id','ip']) -> dict:
        # Decrypts for API responses and internal use
```
Applied to all actuator CRUD endpoints + health monitor.

## Telegram Bot Issue
Both configured tokens return 401 Unauthorized:
- `8711875181:AAHdqTcvCrEr_VXOHe9U1dJ9X8WQCgXK_jg` (from .env)
- `8711875181:AAHQN9oNF5LaoU1bmTuU0JW-hwc31_qeCs4` (user-provided)

**Resolution needed**: Revoke current token in @BotFather → generate new → update `.env` → restart API.

## Verification Commands
```bash
# Health check
curl http://localhost:3001/health
# {"status":"ok","version":"0.1.0"}

# Full auth flow
TOKEN=$(curl -s -X POST http://localhost:3001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"BabaYaga#878"}' | jq -r .access_token)

# Actuators with decrypted config
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:3001/api/v1/sites/00bab373-4b0b-4a82-899b-316b493f0935/actuators

# Admin endpoints (superuser only)
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:3001/api/v1/auth/admin/invites
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:3001/api/v1/auth/admin/audit?limit=10

# Dashboard
curl http://localhost:3000
```

## Git
```bash
cd /home/thomas/SuperGuard && git push flash main
# Commit: d9f239f - PostgreSQL migration + DetectionEngine async fix + DB pool fix
```

## Remaining TODO
1. **Telegram Bot Token**: Generate new via @BotFather → update `.env` → restart API
2. **Actuator Online Status**: Investigate Tuya connectivity / MAC discovery
3. **MediaMTX**: Configure WebRTC/HLS for Dashboard stream viewer
4. **Docker Compose**: Full stack orchestration
5. **CI/CD Pipeline**: GitHub Actions for build/test/deploy