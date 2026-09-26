---
name: fastapi-production-security
description: "FastAPI hardening: JWT RS256, WebSocket auth, Fernet, RBAC."
category: devops
trigger: "Hardening FastAPI for production: JWT auth, WebSocket security, encryption, RBAC, audit logging, PostgreSQL migrations, admin dashboard"
---

# FastAPI Production Security Hardening

Comprehensive guide for securing FastAPI applications with enterprise-grade security features.

## Architecture Overview

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Dashboard     │────▶│     API         │────▶│   PostgreSQL    │
│   (React)       │     │   (FastAPI)     │     │   + Alembic     │
│   Port 3000     │     │   Port 3001     │     │                 │
└─────────────────┘     └────────┬────────┘     └─────────────────┘
                                 │
                    ┌────────────┴────────────┐
                    ▼                         ▼
            ┌───────────────┐         ┌───────────────┐
            │    Redis      │         │  WebSocket    │
            │  (Pub/Sub)    │         │  (Redis)      │
            └───────────────┘         └───────────────┘
```

## Phase 1: JWT Authentication (RS256)

### Key Generation
```bash
mkdir -p keys
openssl genrsa -out keys/private.pem 2048
openssl rsa -in keys/private.pem -pubout -out keys/public.pem
```

### Security Config (config.py)
```python
class Settings(BaseSettings):
    jwt_algorithm: str = "RS256"
    jwt_private_key_path: str = "./keys/private.pem"
    jwt_public_key_path: str = "./keys/public.pem"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    # NO HS256 fallback - enforce RSA keys
```

### Token Creation (security.py)
```python
def create_access_token(subject: str, user_id: str, roles: List[str]) -> str:
    private_key = _load_key(settings.jwt_private_key_path)
    if not private_key:
        raise RuntimeError("RSA private key not found")
    return jwt.encode(payload, private_key, algorithm=settings.jwt_algorithm)

def decode_token(token: str) -> Optional[dict]:
    public_key = _load_key(settings.jwt_public_key_path)
    if not public_key:
        raise RuntimeError("RSA public key not found")
    return jwt.decode(token, public_key, algorithms=[settings.jwt_algorithm])
```

## Phase 2: WebSocket JWT Authentication

### Endpoint with Token Validation
```python
@router.websocket("/ws/{site_id}")
async def websocket_endpoint(websocket: WebSocket, site_id: str):
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4401, reason="Missing token")
        return
    
    payload = decode_token(token)
    if not payload:
        await websocket.close(code=4401, reason="Invalid token")
        return
    
    await redis_manager.connect(websocket, site_id)
    # ... handle connection
```

### Redis Pub/Sub for Multi-Worker
```python
class RedisConnectionManager:
    async def initialize(self):
        self._redis = redis.from_url(settings.redis_url)
        self._pubsub = self._redis.pubsub()
        await self._pubsub.subscribe(settings.redis_pubsub_channel)
        self._listener_task = asyncio.create_task(self._listen())
    
    async def broadcast(self, site_id: str, message: dict):
        await self._redis.publish(
            settings.redis_pubsub_channel,
            json.dumps({"site_id": site_id, "payload": message})
        )
```

## Phase 3: Fernet Encryption for Sensitive Config

### Encryption Utility (encryption.py)
```python
class ActuatorEncryption:
    def __init__(self):
        key = settings.encryption_key or Fernet.generate_key().decode()
        self._fernet = Fernet(key.encode())
    
    def encrypt_dict(self, config: dict, fields: List[str] = None) -> dict:
        fields = fields or ['local_key', 'password', 'device_id', 'ip']
        result = dict(config)
        for field in fields:
            if field in result and result[field]:
                result[field] = self.encrypt(str(result[field]))
        return result
    
    def decrypt_dict(self, config: dict, fields: List[str] = None) -> dict:
        # ... decrypt sensitive fields
```

### Integration in Actuator Endpoints
```python
@router.post("/sites/{site_id}/actuators")
async def create_actuator(req: ActuatorCreate, ...):
    encryption = get_encryption()
    req.config = encryption.encrypt_dict(req.config or {})
    # ... save to DB
```

## Phase 4: Invite-Only Registration with RBAC

### Models
```python
class UserRole(str, enum.Enum):
    ADMIN = "admin"
    OPERATOR = "operator"
    VIEWER = "viewer"

class InviteToken(Base):
    token: str = Column(String(64), unique=True, index=True)
    created_by: str = Column(GUID, ForeignKey("users.id"))
    site_id: Optional[str] = Column(GUID, ForeignKey("sites.id"))
    role: UserRole = Column(Enum(UserRole), default=UserRole.VIEWER)
    max_uses: int = Column(Integer, default=1)
    used_count: int = Column(Integer, default=0)
    expires_at: Optional[datetime] = Column(DateTime)

class AuditLog(Base):
    user_id: Optional[str] = Column(GUID, ForeignKey("users.id"))
    action: str = Column(String(64), index=True)
    resource_type: Optional[str] = Column(String(64))
    resource_id: Optional[str] = Column(GUID)
    details: dict = Column(JSON, default=dict)
    ip_address: Optional[str] = Column(String(45))
    user_agent: Optional[str] = Column(String(255))
```

### Registration Endpoint
```python
@router.post("/register")
async def register(req: RegisterRequest, request: Request, db: AsyncSession):
    if not req.invite_token:
        raise HTTPException(400, "Invite token required")
    
    invite = await db.execute(select(InviteToken).where(InviteToken.token == req.invite_token))
    if not invite or invite.used_count >= invite.max_uses:
        raise HTTPException(400, "Invalid or exhausted invite")
    
    user = User(username=req.username, email=req.email, ...)
    db.add(user)
    
    if invite.site_id:
        site_user = SiteUser(site_id=invite.site_id, user_id=user.id, role=invite.role)
        db.add(site_user)
    
    invite.used_count += 1
    await log_audit(db, user.id, "register", "user", user.id, {...}, request)
```

### Admin Endpoints (require_admin dependency)
```python
@router.post("/admin/invites")
async def create_invite(req: InviteTokenCreate, user: User = Depends(require_admin), db: AsyncSession):
    token = secrets.token_urlsafe(32)
    invite = InviteToken(token=token, created_by=user.id, site_id=req.site_id, role=req.role, ...)
    db.add(invite)
    await log_audit(db, user.id, "invite_create", "invite_token", invite.id, {...})
    return invite

@router.get("/admin/audit")
async def list_audit_logs(limit: int = 100, ..., user: User = Depends(require_admin), db: AsyncSession):
    return await db.execute(select(AuditLog).order_by(desc(AuditLog.created_at)).limit(limit))
```

## Phase 5: PostgreSQL + Alembic Migrations

### Database Config
```python
class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./superguard.db"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "superguard"
    postgres_password: str = "superguard"
    postgres_db: str = "superguard"
    
    @property
    def database_url_async(self) -> str:
        if self.postgres_host:
            return f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        return self.database_url
```

### Alembic Setup
```bash
# alembic.ini
sqlalchemy.url = postgresql+asyncpg://superguard:superguard@localhost:5432/superguard

# alembic/env.py - use sync URL for migrations
sync_url = url.replace("postgresql+asyncpg://", "postgresql+psycopg2://")
connectable = create_engine(sync_url, poolclass=pool.NullPool)
```

### Permissions
```sql
CREATE DATABASE superguard;
CREATE USER superguard WITH ENCRYPTED PASSWORD 'superguard';
GRANT ALL PRIVILEGES ON DATABASE superguard TO superguard;
GRANT CREATE ON SCHEMA public TO superguard;
ALTER SCHEMA public OWNER TO superguard;
```

## Phase 6: Dashboard Admin UI (React)

### System Page with Admin Tabs
```tsx
const System = () => {
  const isAdmin = isAuthenticated && user?.is_superuser;
  const { invites, createInvite, revokeInvite } = useInviteTokens();
  const { logs: auditLogs } = useAuditLogs({ limit: 100 });
  
  return (
    <Tabs>
      <TabsTrigger value="general">General</TabsTrigger>
      <TabsTrigger value="backup">Backup</TabsTrigger>
      <TabsTrigger value="logs">Logs</TabsTrigger>
      {isAdmin && (
        <>
          <TabsTrigger value="invites">Invite Tokens</TabsTrigger>
          <TabsTrigger value="audit">Audit Log</TabsTrigger>
        </>
      )}
    </Tabs>
  );
};
```

### Create Invite Dialog
```tsx
function CreateInviteDialog({ onSuccess }) {
  const [site_id, setSiteId] = useState('');
  const [role, setRole] = useState('viewer');
  const [max_uses, setMaxUses] = useState(1);
  const { createInvite } = useInviteTokens();
  
  const handleSubmit = async (e) => {
    e.preventDefault();
    await createInvite({ site_id, role, max_uses, expires_days });
    onSuccess();
  };
  
  return (
    <form onSubmit={handleSubmit}>
      <Select value={role} onValueChange={setRole}>
        <SelectItem value="admin">Admin</SelectItem>
        <SelectItem value="operator">Operator</SelectItem>
        <SelectItem value="viewer">Viewer</SelectItem>
      </Select>
      <Input type="number" min="1" value={max_uses} ... />
    </form>
  );
}
```

## Common Pitfalls & Fixes

| Issue | Solution |
|-------|----------|
| `asyncpg` missing | `sudo apt-get install python3-asyncpg` |
| `psycopg2` missing for alembic | `sudo apt-get install python3-psycopg2` |
| Migration import error | Add `import sys; sys.path.insert(0, os.path.dirname(...))` in env.py |
| Duplicate index error | Drop schema: `DROP SCHEMA public CASCADE; CREATE SCHEMA public;` |
| Permission denied | `GRANT CREATE ON SCHEMA public TO user; ALTER SCHEMA public OWNER TO user;` |
| WebSocket 4401 | Check token in query params: `?token=<jwt>` |
| HS256 fallback | Remove fallback, enforce RSA keys only |

## Testing Checklist

- [ ] JWT RS256 tokens generate/verify correctly
- [ ] WebSocket rejects connections without token (4401)
- [ ] WebSocket accepts valid token, broadcasts via Redis
- [ ] Actuator config encrypts/decrypts sensitive fields
- [ ] Registration fails without invite token
- [ ] Admin can create/revoke invite tokens
- [ ] Non-admin gets 403 on `/admin/*` endpoints
- [ ] Audit logs capture login, register, invite_create
- [ ] Alembic migration runs clean on fresh PostgreSQL
- [ ] Dashboard shows admin tabs only for superuser

## References

- `references/alembic-env.md` - Complete alembic env.py with sync URL workaround
- `references/redis-manager.py` - RedisConnectionManager implementation
- `references/detection-engine-inline.md` - Inlined detection classes replacing legacy superguard module
- `references/system-page.tsx` - Full System.tsx with admin tabs

## Templates

- `templates/alembic.ini` - Alembic config with asyncpg URL
- `templates/alembic-env.py` - Alembic env.py with sync URL for migrations
- `templates/docker-compose.yml` - Full stack: api + redis + postgres + mediamtx

## Scripts

- `scripts/setup-postgres.sh` - PostgreSQL user/db/permissions setup
- `scripts/generate-rsa-keys.sh` - Generate JWT RSA key pair
- `scripts/run-migrations.sh` - Run alembic upgrade head