# Auth Flow: Username/Password + Invite Registration — 2026-08-23

## Context
User corrected the auth flow:
- **Login**: `username` + `password` (NOT email)
- **Registration**: By invite token only (admin creates invites → users register)
- **No public registration** — invite-only system

## API Endpoints

### Login
```
POST /api/v1/auth/login
Body: { "username": "string", "password": "string" }
Response: { "access_token": "jwt", "refresh_token": "jwt", "token_type": "bearer", "expires_in": 900 }
```

### Admin Creates Invite
```
POST /api/v1/admin/invites
Headers: Authorization: Bearer <admin_token>
Body: { "description": "string", "expires_in_hours": 24 }
Response: { "token": "invite_token", "expires_at": "iso8601" }
```

### User Registers with Invite
```
POST /api/v1/auth/register
Body: { "username": "string", "password": "string", "invite_token": "string" }
Response: { "access_token": "jwt", "refresh_token": "jwt", "token_type": "bearer", "expires_in": 900 }
```

### Auto-Login After Register
The register endpoint returns tokens directly — no separate login call needed.

## Frontend Flow (Onboarding.tsx)

```tsx
// 1. Username + Password fields (invisible, mapped to background)
// 2. Enter on password → login()
// 3. Invisible "Register by Invite" button → navigate('/register')

// /register page: asks for username, password, invite_token
// On submit: POST /api/v1/auth/register → tokens → redirect to /dashboard
```

## Backend Validation (FastAPI)

```python
# app/api/v1/auth.py
@router.post("/login")
async def login(credentials: LoginRequest):
    user = await authenticate_user(credentials.username, credentials.password)
    if not user:
        raise HTTPException(401, "Invalid credentials")
    return create_tokens(user)

@router.post("/register")
async def register(data: RegisterRequest):
    # Validate invite token
    invite = await validate_invite(data.invite_token)
    if not invite:
        raise HTTPException(400, "Invalid or expired invite")
    # Create user
    user = await create_user(data.username, data.password)
    # Mark invite used
    await mark_invite_used(invite.id)
    return create_tokens(user)
```

## Admin Invite Management (Dashboard)

Admin can:
- Create invites with description + expiry
- List pending/used invites
- Revoke unused invites

Dashboard page: `/admin/invites` (protected, admin only)

## Testing

```bash
# 1. Admin login
TOKEN=$(curl -s -X POST http://localhost:3001/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"BabaYaga#878"}' | jq -r .access_token)

# 2. Create invite
INVITE=$(curl -s -X POST http://localhost:3001/api/v1/admin/invites \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"description":"test user","expires_in_hours":24}' | jq -r .token)

# 3. Register with invite
curl -s -X POST http://localhost:3001/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"username\":\"newuser\",\"password\":\"NewPass123!\",\"invite_token\":\"$INVITE\"}"
```

## Pitfalls
- **Username uniqueness** — enforced at DB level, returns 400 on duplicate
- **Password policy** — min 8 chars, 1 uppercase, 1 number, 1 special (configurable)
- **Invite expiry** — default 24h, max 168h (7 days)
- **Invite single-use** — marked used after registration, cannot be reused
- **Rate limiting** — login attempts limited (5/min per IP)