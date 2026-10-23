# SuperGuard Authentication & Authorization Patterns

## Invite-Only Registration Flow

### 1. Admin Creates Invite Token
```bash
POST /api/v1/auth/admin/invites
{
  "site_id": "00bab373-4b0b-4a82-899b-316b493f0935",
  "role": "operator",
  "max_uses": 5,
  "expires_days": 7
}
```
Returns token: `YZThOtMWo5kNwuL9vyxlNTTUFxvGYCVSkpYmR0MlRj0`

### 2. User Registers with Invite
```bash
POST /api/v1/auth/register
{
  "username": "operator1",
  "email": "operator1@example.com",
  "password": "TestPass123",
  "full_name": "Operator One",
  "invite_token": "YZThOtMWo5kNwuL9vyxlNTTUFxvGYCVSkpYmR0MlRj0"
}
```

### 3. Login with Username/Password
```bash
POST /api/v1/auth/login
{
  "username": "operator1",
  "password": "TestPass123"
}
```

## RBAC System

### User Roles
- `ADMIN` - Full access to site management
- `OPERATOR` - Can manage cameras/actuators/alarms
- `VIEWER` - Read-only access

### Role Assignment
Via `site_users` table linking User → Site with Role enum.

### Admin Check
```python
async def require_admin_with_db(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    if user.is_superuser:
        return user
    result = await db.execute(
        select(SiteUser).where(SiteUser.user_id == user.id, SiteUser.role == UserRole.ADMIN)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=403, detail="Admin role required")
    return user
```

## Audit Logging

All actions logged to `audit_logs` table:
- `login`, `login_failed`
- `register`
- `invite_create`, `invite_revoke`
- Any CRUD operations on resources

Visible only to admin via:
```bash
GET /api/v1/auth/admin/audit?limit=100&offset=0
```

## Default Admin Setup

```sql
-- User
INSERT INTO users (id, username, email, hashed_password, full_name, is_active, is_superuser)
VALUES ('uuid', 'admin', 'admin@stmaria.org', '$2b$12$...', 'Administrator', 1, 1);

-- SiteUser with ADMIN role
INSERT INTO site_users (id, site_id, user_id, role)
VALUES ('uuid', '00bab373-4b0b-4a82-899b-316b493f0935', 'admin_id', 'ADMIN');
```

## Database Migration Notes

### Adding username column to existing users table
```sql
ALTER TABLE users ADD COLUMN username VARCHAR(64);
UPDATE users SET username = substr(email, 1, instr(email, '@') - 1) WHERE username IS NULL;
-- Handle duplicates manually
CREATE UNIQUE INDEX ix_users_username ON users(username);
```

### New tables
```sql
CREATE TABLE audit_logs (...);
CREATE TABLE invite_tokens (...);
```

## Port Configuration
- API: 3001 (SuperGuard range 3000-3010)
- Dashboard: 3000
- PXNode: 8080, 8000 (separate, do not modify)