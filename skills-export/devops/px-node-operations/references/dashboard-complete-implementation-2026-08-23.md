# Dashboard Complete Implementation (2026-08-23)

## Overview
Full 11-page dashboard implementation with real API integration, zero simulations.

## Pages Implemented
| Page | Route | Features |
|------|-------|----------|
| Dashboard | `/dashboard/` | System info, user profile, transport overview with protocol toggles |
| Transport | `/transport/` | All protocols with Onion addresses, ports, toggle switches |
| Onion | `/onion/` | Copy Onion addresses to clipboard |
| Bridge | `/bridge/` | SimpleX Bridge status, group ID, peers, refresh |
| Logs | `/logs/` | Level filter (CRITICAL/ERROR/WARNING/INFO/DEBUG), search |
| Metrics | `/metrics/` | Uptime, memory, CPU, goroutines + all metrics table |
| Invites | `/invites/` | Create, copy code, revoke active invites |
| Users | `/users/` | List, activate/deactivate, roles, PIN status |
| Audit | `/audit/` | Security audit logs table |
| Settings | `/settings/` | PIN change with validation (4 digits, match confirmation) |
| Network | `/network/` | External/internal IPs, interfaces table with MAC/status/MTU |

## Technical Details

### JavaScript Architecture (`dashboard/assets/js/main.js`)
- **UserDashboard class** — Single class managing all 11 pages
- **apiRequest()** — Centralized API caller with Bearer token from localStorage
- **loadPage(page)** — Route handler dispatching to render methods
- **renderXxx()** methods — Each page fetches real API data and renders HTML
- **toggleProtocol()** — PATCH `/api/paranoidx/protocol` for transport toggles
- **Auto-refresh** — 30s interval per active page
- **Toast notifications** — Error=5s, info=3s, success/error/warning types

### CSS Architecture (`dashboard/assets/css/main.css`)
- **CSS Variables** — Complete dark theme with cyan/green/amber/red/purple accents
- **Responsive** — Sidebar collapses on mobile with overlay
- **Components** — Cards, tables, forms, badges, buttons, modals, toasts, spinners

### HTML Structure (`dashboard/pages/dashboard.html`)
- **Sidebar** — 11 nav items grouped: Overview, Transport, Monitoring, Admin, System
- **Header** — Page title/subtitle, status indicator, menu toggle (mobile)
- **Main** — Dynamic content container `#main`
- **Scripts** — Loads `/dashboard/assets/js/main.js`

### API Integration
All endpoints verified working with Bearer token:
```
GET  /api/health, /api/version, /api/user/profile
GET  /api/paranoidx/status, /api/paranoidx/logs
GET  /api/bridge/status
GET  /api/admin/invites, /api/admin/users, /api/admin/audit-logs, /api/admin/stats
GET  /api/transport/info, /api/transport/health, /api/transport/status
GET  /api/admin/metrics/system
POST /api/auth/login, /api/auth/logout
POST /api/admin/invites
DELETE /api/admin/invites/:code
PATCH  /api/admin/users/:id
PATCH  /api/paranoidx/protocol
PATCH  /api/user/profile
```

### Auth Flow
1. **Login page** (`/`) — Transparent fields, eye button, background image
2. **POST /api/auth/login** — Returns access_token + refresh_token + sets HttpOnly cookie
3. **localStorage** — Stores access_token, refresh_token for JS API calls
4. **Cookie** — HttpOnly; SameSite=Lax; Max-Age=900 for browser-based auth
5. **Redirect** — `window.location.href = '/dashboard/'`
6. **OptionalAuth middleware** — Reads cookie → serves dashboard.html if authenticated

## Key Learnings

### 1. Cookie + Bearer Dual Auth
The OptionalAuth middleware checks BOTH Authorization header AND cookie:
```go
// Authorization header (API clients)
authHeader := r.Header.Get("Authorization")

// Cookie (browser)
cookie, err := r.Cookie("access_token")
```
This allows both API clients and browser sessions to work seamlessly.

### 2. Dashboard Route Protection
All dashboard routes use OptionalAuth → serve dashboard.html if authenticated, login.html if not:
```go
for _, route := range dashboardRoutes {
    handler := authService.OptionalAuth(http.HandlerFunc(func(w, r) {
        if _, ok := authService.GetUserFromContext(r.Context()); ok {
            http.ServeFile(w, r, filepath.Join(dataDir, "dashboard.html"))
        } else {
            http.ServeFile(w, r, filepath.Join(dataDir, "login.html"))
        }
    }))
    mux.Handle(route, handler)
}
```

### 3. Eye Button Toggle
```javascript
eyeBtn.addEventListener('click', () => {
    const isPassword = passwordField.type === 'password';
    passwordField.type = isPassword ? 'text' : 'password';
    eyeBtn.classList.toggle('toggled', !isPassword);
});
```

### 4. MapGrid Saved to Vault
Grid overlay CSS saved to `/home/thomas/ParanoidX/vault/MapGrid.css` for future mapping sessions:
```css
body::after {
  content: '';
  position: absolute; top: 0; left: 0; right: 0; bottom: 0;
  background-image: 
    linear-gradient(90deg, rgba(255,255,255,0.3) 1px, transparent 1px),
    linear-gradient(0deg, rgba(255,255,255,0.3) 1px, transparent 1px);
  background-size: 10px 10px, 10px 10px;
  background-repeat: repeat, repeat;
}
```

## Git Push to USB
```bash
cd /home/thomas/ParanoidX
git add -A
git commit -m "message"
git push --set-upstream usb master
```
Remote: `/run/media/thomas/1c23f291-16dd-4af8-a9a9-0460511e75dd/git/ParanoidX.git`