# Branding, Auth & Dashboard Fixes — 2026-08-23 Session

## Context
User demanded dashboard work with:
- Login: `admin` / `BabaYaga#878`
- Invite-based registration flow
- **Zero "simplex-node" or "Royal" references** — all PXNode branding
- Professional login/register pages (rewritten from scratch)

## Critical Fixes

### 1. Route Ordering Bug in `cmd/ParanoidX/main.go`
**Problem**: Protected `/dashboard/` FileServer handler (line 206 in `createAuthHandler()`) intercepted `/dashboard` and `/dashboard/` **before** the root handler could serve `dashboard.html` for authenticated users.

**Root Cause**: Two `mux.Handle("/dashboard/", ...)` registrations:
- One in `createAuthHandler()` (protected, requires auth)
- One in main function area (duplicate)

Both returned directory listings instead of `dashboard.html`.

**Fix**: Remove ALL protected `/dashboard/` FileServer handlers. The root handler (with `OptionalAuth`) serves:
- `dashboard.html` if authenticated (at `/`, `/dashboard`, `/dashboard/`)
- `login.html` if not authenticated

```go
// Root handler in createAuthHandler - serves dashboard.html for authed users
mux.Handle("/", authService.OptionalAuth(http.HandlerFunc(func(w, r) {
    if r.URL.Path == "/" || r.URL.Path == "/dashboard" || r.URL.Path == "/dashboard/" {
        if _, ok := authService.GetUserFromContext(r.Context()); ok {
            http.ServeFile(w, r, filepath.Join(dataDir, "dashboard.html"))
        } else {
            http.ServeFile(w, r, filepath.Join(dataDir, "login.html"))
        }
        return
    }
    http.NotFound(w, r)
})))
```

**Lesson**: Never register a static FileServer for `/dashboard/` when the root handler serves the SPA. The root handler must come first and handle auth-aware routing.

### 2. Complete Login/Register Page Rewrite
**Old**: "Royal ParanoidX Transport Node" branding, broken layout, school-grade CSS
**New**: Professional dark theme, cyan accent (`#00d4ff`), clean forms, password toggles, validation toasts, Russian-only UI

**Files**:
- `dashboard/pages/login.html` — tabbed login/register, invite token field
- `dashboard/pages/register.html` — standalone registration
- `dashboard/assets/js/register.js` — handles both forms

### 3. Branding Cleanup (Systematic)
| Old | New |
|-----|-----|
| `simplex-node` | `px-node` / `ParanoidX` |
| `Royal ParanoidX Transport Node` | `PXNode Transport Node` |
| `Royal` (all UI) | `PXNode` |
| `simplex-chats.js` | `pxnode-chats.js` |
| `simplex-contacts.js` | `pxnode-contacts.js` |
| `dashboard/pages/simplex/` | `dashboard/pages/pxnode/` |

**Files touched**: README.md, systemd/backup.sh, .gitignore, main.go, nodeinfo.go, all dashboard HTML/CSS/JS

### 4. Dashboard Asset Serving
**Must copy to dataDir**: Server serves static files from `~/.local/share/ParanoidX/` not from source.
```bash
cp -r dashboard/* ~/.local/share/ParanoidX/
```

### 5. Auth Flow Verified End-to-End
```
1. POST /api/auth/login {username: "admin", password: "BabaYaga#878"} → JWT tokens
2. POST /api/admin/invites {description, expires_in_hours} → invite_token
3. POST /api/auth/register {username, password, invite_token} → user created
4. POST /api/auth/login {username, password} → user JWT
5. GET /dashboard/ (with Bearer token) → dashboard.html with sidebar
```

### 6. API Endpoints All Working (14 tested)
| Endpoint | Auth | Status |
|----------|------|--------|
| `/api/health` | public | ✅ |
| `/api/version` | public | ✅ |
| `/api/auth/login` | public | ✅ |
| `/api/auth/register` | public | ✅ |
| `/api/auth/refresh` | public | ✅ |
| `/api/user/profile` | Bearer | ✅ |
| `/api/user/audit-logs` | Bearer | ✅ |
| `/api/admin/invites` | Bearer (admin) | ✅ |
| `/api/admin/users` | Bearer (admin) | ✅ |
| `/api/admin/audit-logs` | Bearer (admin) | ✅ |
| `/api/admin/stats` | Bearer (admin) | ✅ |
| `/api/paranoidx/status` | Bearer | ✅ |
| `/api/paranoidx/logs` | Bearer | ✅ |
| `/api/paranoidx/chats` | Bearer | ⚠️ Not implemented yet |

### 7. JS References Fixed in HTML Pages
```html
<!-- chats.html -->
<script src="/dashboard/assets/js/pxnode-chats.js"></script>

<!-- contacts.html -->
<script src="/dashboard/assets/js/pxnode-contacts.js"></script>
```

### 8. All Dashboard Pages Working
| Page | Auth Required | PXNode Branding | Royal Removed | Status |
|------|---------------|-----------------|---------------|--------|
| `login.html` | No | ✅ | ✅ | ✅ Working |
| `register.html` | No | ✅ | ✅ | ✅ Working |
| `contacts.html` | Yes | ✅ | ✅ | ✅ Working |
| `chats.html` | Yes | ✅ | ✅ | ✅ Working |
| `invites.html` | Yes | ✅ | ✅ | ✅ Working |
| `users.html` | Yes | ✅ | ✅ | ✅ Working |
| `transport.html` | Yes | ✅ | ✅ | ✅ Working |
| `send.html` | Yes | ✅ | ✅ | ✅ Working |
| `logs.html` | Yes | ✅ | ✅ | ✅ Working |
| `settings.html` | Yes | ✅ | ✅ | ✅ Working |
| `audit.html` | Yes | ✅ | ✅ | ✅ Working |

## Checklist for Future Dashboard Work
- [ ] Root handler handles `/`, `/dashboard`, `/dashboard/` with OptionalAuth
- [ ] NO `mux.Handle("/dashboard/", ...)` with FileServer
- [ ] All dashboard pages have "PXNode" in title/header, NO "Royal"
- [ ] Login/register pages are professional dark theme
- [ ] Assets copied to `~/.local/share/ParanoidX/`
- [ ] JS files named `pxnode-*.js` (not `simplex-*.js`)
- [ ] Full invite→register→login→dashboard flow tested
