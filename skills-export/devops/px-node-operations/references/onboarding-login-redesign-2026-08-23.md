# PXNode Onboarding Login Redesign — 2026-08-23

## Context
User demanded complete rebrand from `simplex-node`/`Royal` → `PXNode` and a new onboarding login page with specific design requirements.

## Design Spec (from user)
- **Background**: Darkest green `#0a1a0a` with subtle glow patterns
- **Center image**: User-provided image (`onboarding-center.jpg`) displayed above form
- **3 numbered input cells** (1, 2, 3) with semi-transparent red background `rgba(255, 51, 85, 0.15)`
  - Cell 1: Username (text)
  - Cell 2: Password (with show/hide toggle)
  - Cell 3: Invite token (text)
- **INVITE ONBOARDING button**: Gradient green/cyan, uppercase, registers new user via `/api/auth/register`
- **Auto-login** after successful registration → redirects to `/dashboard/`

## Implementation Files
| File | Purpose |
|------|---------|
| `dashboard/pages/login.html` | Complete rewrite with embedded CSS + JS |
| `dashboard/assets/images/onboarding-center.jpg` | Center image (copied from user Downloads) |
| `dashboard/assets/js/send.js` | Created for send.html page |

## Key Fixes Applied
1. **Route ordering fix** — Removed protected `/dashboard/` handler in `createAuthHandler()` that intercepted `/dashboard` before root handler could serve `dashboard.html`
2. **JS renaming** — `simplex-chats.js` → `pxnode-chats.js` (class `PXNodeChats`), `simplex-contacts.js` → `pxnode-contacts.js` (class `PXNodeContacts`)
3. **All legacy refs removed** — No `simplex`, no `Royal` in any HTML/JS/CSS
4. **Data dir sync** — All dashboard files copied to `/home/thomas/.local/share/ParanoidX/`

## Auth Flow (verified end-to-end)
```
Admin login (admin/BabaYaga#878)
    → POST /api/admin/invites → invite_token
    → User opens /login → fills 3 fields → clicks INVITE ONBOARDING
    → POST /api/auth/register → auto-login
    → POST /api/auth/login → JWT tokens
    → Redirect to /dashboard/ → sidebar + PXNode branding
```

## Verification Commands
```bash
# Test login page
curl http://localhost:8080/login | grep -E "PXNode|onboarding-center|cell-[123]|INVITE ONBOARDING"

# Test full flow
TOKEN=$(curl -s -X POST http://localhost:8080/api/auth/login -H "Content-Type: application/json" -d '{"username":"admin","password":"BabaYaga#878"}' | jq -r .access_token)
INVITE=$(curl -s -X POST http://localhost:8080/api/admin/invites -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"description":"test","expires_in_hours":24}' | jq -r .token)
curl -s -X POST http://localhost:8080/api/auth/register -H "Content-Type: application/json" -d "{\"username\":\"test\",\"password\":\"TestPass123!\",\"invite_token\":\"$INVITE\"}"
```

## Pitfalls to Avoid
- **Port mismatch**: Binary defaults to `:8000` with wrong data dir. Must start with `-listen 0.0.0.0:8080 -data /home/thomas/.local/share/ParanoidX`
- **Route interception**: Any handler on `/dashboard/` in `createAuthHandler()` breaks root `/` dashboard serving. Root handler serves `dashboard.html` for authenticated users.
- **Image path**: Must copy to both `dashboard/assets/images/` AND `.local/share/ParanoidX/assets/images/`
- **Process cleanup**: Always `pkill -9 -f ParanoidX` before restart to avoid port conflicts