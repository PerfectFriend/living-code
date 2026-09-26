# PXNode Go Dashboard Patterns

## Overview
The PXNode project uses a **Go server-side rendered dashboard** (HTML + Vanilla JS) served from `/dashboard/` routes, NOT React/Vite. This is a separate implementation from the SuperGuard React dashboard.

## Architecture
- Go HTTP server serves `dashboard.html` from `dataDir` (`/home/thomas/.local/share/ParanoidX/`)
- Static assets under `/dashboard/assets/` (CSS, JS, images)
- Client-side routing via JavaScript `window.dashboard.loadPage(page)`
- All pages served from same HTML - content rendered dynamically by JS

## Routes (in `cmd/ParanoidX/main.go`)
All dashboard routes must be listed in OptionalAuth handler condition:
```go
if r.URL.Path == "/" || r.URL.Path == "/dashboard" || r.URL.Path == "/dashboard/" ||
   r.URL.Path == "/transport" || r.URL.Path == "/transport/" ||
   r.URL.Path == "/onion" || r.URL.Path == "/onion/" ||
   r.URL.Path == "/bridge" || r.URL.Path == "/bridge/" ||
   r.URL.Path == "/logs" || r.URL.Path == "/logs/" ||
   r.URL.Path == "/metrics" || r.URL.Path == "/metrics/" ||
   r.URL.Path == "/invites" || r.URL.Path == "/invites/" ||
   r.URL.Path == "/users" || r.URL.Path == "/users/" ||
   r.URL.Path == "/audit" || r.URL.Path == "/audit/" ||
   r.URL.Path == "/settings" || r.URL.Path == "/settings/" ||
   r.URL.Path == "/network" || r.URL.Path == "/network/" ||
   r.URL.Path == "" { ... }
```

## Dashboard JS (`dashboard/assets/js/main.js`) - Class Structure
```javascript
class UserDashboard {
  constructor() {
    this.token = localStorage.getItem('access_token');
    this.refreshInterval = null;
    this.currentPage = 'dashboard';
  }
  
  async apiRequest(endpoint, options = {}) {
    // Adds Authorization: Bearer <token> header
    // Handles 401 → redirect to /login
  }
  
  async loadPage(page) { /* routes to renderX() methods */ }
  async renderDashboard() { /* system info, user profile, transport overview */ }
  async renderTransport() { /* protocol cards with toggle switches */ }
  async renderOnion() { /* onion addresses with copy buttons */ }
  async renderBridge() { /* SimpleX bridge status with refresh */ }
  async renderLogs() { /* filterable log table */ }
  async renderMetrics() { /* /api/admin/metrics/system */ }
  async renderInvites() { /* CRUD: create, list, revoke */ }
  async renderUsers() { /* list, toggle active, change role */ }
  async renderAudit() { /* audit logs table */ }
  async renderSettings() { /* PIN management */ }
  async renderNetwork() { /* /api/transport/info */ }
  async toggleProtocol(name, enabled) { /* PATCH /api/paranoidx/protocol */ }
  showToast(message, type) { /* error=5s, info=3s, slide-in animation */ }
  startAutoRefresh() { /* 30s interval with jitter */ }
}
```

## API Endpoints Used by Dashboard
| Page | Endpoints |
|------|-----------|
| Dashboard | `/api/health`, `/api/user/profile`, `/api/paranoidx/status` |
| Transport | `/api/paranoidx/status`, `/api/paranoidx/protocol` (PATCH) |
| Onion | `/api/paranoidx/status` |
| Bridge | `/api/bridge/status` |
| Logs | `/api/paranoidx/logs?limit=200` |
| Metrics | `/api/admin/metrics/system` |
| Invites | `/api/admin/invites` (GET/POST), `/api/admin/invites/:id` (DELETE) |
| Users | `/api/admin/users` (GET), `/api/admin/users?id=X` (PATCH) |
| Audit | `/api/admin/audit-logs?limit=200` |
| Settings | `/api/user/profile` (GET/PATCH for PIN) |
| Network | `/api/transport/info` |

## Authentication Flow
1. `POST /api/auth/login` → returns JWT + sets `HttpOnly` cookie `access_token`
2. Client stores token in `localStorage` + receives cookie
3. Immediate redirect: `window.location.href = '/dashboard/'`
4. `OptionalAuth` middleware reads cookie → authenticated → serves `dashboard.html`
5. All API calls use `Authorization: Bearer <token>` header

## Static Assets
- `/dashboard/assets/css/main.css` — ~20KB, CSS variables theme
- `/dashboard/assets/js/main.js` — ~40KB, UserDashboard class
- `/dashboard/assets/images/onboarding-center.jpg` — background image

## CSS Variables (PXNode Dashboard)
Defined in `dashboard/assets/css/main.css`:
```css
:root {
  --bg-primary: #0a0e14;
  --bg-secondary: #111820;
  --bg-tertiary: #1a2330;
  --bg-card: #151d2a;
  --bg-hover: #1e2a3a;
  --fg-primary: #e8f0f8;
  --fg-secondary: #a0b8d0;
  --fg-muted: #688098;
  --accent-cyan: #00d4ff;
  --accent-green: #00ff88;
  --accent-amber: #ffb800;
  --accent-red: #ff3355;
  --accent-purple: #b877ff;
  --border-color: #2a3a4a;
  --border-light: #3a4a5a;
  --radius-sm: 6px;
  --radius-md: 10px;
  --radius-lg: 16px;
  --transition: 0.2s ease;
  --font-mono: 'JetBrains Mono', 'Fira Code', monospace;
  --font-ui: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
}
```

## Key Differences from SuperGuard React Dashboard
| Aspect | PXNode (Go + Vanilla JS) | SuperGuard (React + Vite + TS) |
|--------|---------------------------|--------------------------------|
| Rendering | Server-side HTML + client JS | Full SPA React |
| Routing | Single HTML, JS state | React Router |
| API Base | `/api/` | `/api/v1/` |
| Auth | JWT + HttpOnly cookie | JWT + refresh token |
| Theme | CSS variables in main.css | CSS variables in App.css |
| Pages | 11 pages in one class | Separate React components |

## Verification Commands
```bash
# Test all dashboard routes
curl -H "Authorization: Bearer <token>" http://localhost:8000/
curl -H "Authorization: Bearer <token>" http://localhost:8000/transport/
# ... all 12 routes

# Test all API endpoints
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/paranoidx/status
curl -H "Authorization: Bearer <token>" http://localhost:8000/api/admin/invites
# ... all 12 endpoints

# Check static assets
curl http://localhost:8000/dashboard/assets/css/main.css
curl http://localhost:8000/dashboard/assets/js/main.js
curl http://localhost:8000/dashboard/assets/images/onboarding-center.jpg
```