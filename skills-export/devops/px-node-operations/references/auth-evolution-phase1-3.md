# Auth System Evolution - Phase 1-3 (RC Complete)

## Overview
Complete authentication and authorization system for PXNode/ParanoidX, evolved from zero to production-ready in 3 phases. All features tested and verified.

## Phase 1: Core Auth System ✅

### Features Implemented
- **bcrypt password hashing** (cost configurable via AuthConfig)
- **JWT tokens** (access 15min, refresh 7 days) with HS256 signing
- **PIN verification** (8-digit, 3 attempts, 60s lockout, exponential backoff)
- **Session Lock** — 423 Locked response with exponential backoff: 10m→30m→1h→2h→4h→8h→16h→24h
- **User Roles** — admin, operator with different permissions

### Key Files
- `internal/auth/auth.go` — AuthService, Login, TokenPair, PINManager
- `internal/auth/handlers.go` — HTTP handlers for login, refresh, logout, check, PIN
- `internal/auth/pin.go` — PINManager with lockout logic
- `internal/auth/jwt.go` — JWT generation/validation

### API Endpoints
| Method | Path | Auth | Description |
|--------|------|------|-------------|
| POST | /api/auth/login | public | Username/password → access+refresh tokens |
| POST | /api/auth/refresh | public | Refresh token → new access token |
| GET | /api/auth/check | Bearer | Validate token, return user info |
| POST | /api/auth/logout | Bearer | Invalidate refresh token |
| POST | /api/auth/pin/verify | Bearer | Verify PIN |
| POST | /api/auth/pin/setup | Bearer | Setup new PIN |
| POST | /api/auth/pin/change | Bearer | Change PIN |
| GET | /api/auth/pin/status | public | PIN status (allowed during lockout) |

### Password Policy
- Minimum 8 chars, enforced in registration
- Bcrypt cost configurable (default 12)

## Phase 2: Dashboard UI & Auth Integration ✅

### Dashboard Pages (12 total)
| Page | Path | Auth Required | Purpose |
|------|------|---------------|---------|
| Login | /login | No | Username/password form |
| PIN Setup | /pin-setup | Bearer | Create 8-digit PIN |
| Unlock | /unlock | public | PIN verification for locked session |
| Register | /register | No | Invite token + username + password |
| Main Dashboard | / | Bearer | System overview, stats |
| Transport | /transport | Bearer | VPN/Tor status, onion services |
| Wallet | /wallet | Bearer | Silver price, tokens, external wallets |
| Logs | /logs | Bearer | Unified log viewer with filters |
| Admin Invites | /admin/invites | Admin | Create/revoke invite tokens |
| Admin Users | /admin/users | Admin | List users, toggle active, reset PIN |
| Admin Audit | /admin/audit | Admin | View audit logs |
| Admin Settings | /admin/settings | Admin | System configuration |

### Frontend Assets
- `dashboard/pages/*.html` — Page templates
- `dashboard/assets/js/dashboard.js` — User dashboard logic
- `dashboard/assets/js/admin.js` — Admin panel logic
- `dashboard/assets/js/register.js` — Registration form logic

### Auth Middleware Chain
```go
// Public pages (no auth)
mux.HandleFunc("/login", serveLogin)
mux.HandleFunc("/register", serveRegister)
mux.HandleFunc("/pin-setup", servePinSetup)
mux.HandleFunc("/unlock", serveUnlock)

// Protected: OptionalAuth for root (redirects to login if no auth)
mux.Handle("/", authService.OptionalAuth(http.HandlerFunc(serveDashboard)))

// Protected: RequireAuth for all API
protectedAPI := authService.RequireAuth(apiHandler)
mux.Handle("/api/", protectedAPI)

// Admin only
mux.Handle("/api/admin/", authService.RequireAdmin(adminHandler))
```

## Phase 3: Advanced Features ✅

### 3.1 Login Backoff (IP + Username Tracking)
**File:** `internal/auth/login_backoff.go`

**Algorithm:**
- Track failed attempts by (IP, username) tuple in SQLite `login_attempts` table
- After 3 failures: exponential lockout (10m, 30m, 1h, 2h, 4h, 8h, 16h, 24h)
- After 15 total failures: IP blocked 24h
- Successful login clears attempts for that IP+username

**Database Schema:**
```sql
CREATE TABLE login_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ip TEXT NOT NULL,
    username TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    locked_until INTEGER NOT NULL DEFAULT 0,
    total_failures INTEGER NOT NULL DEFAULT 0,
    last_attempt INTEGER NOT NULL,
    UNIQUE(ip, username)
);
```

**Key Functions:**
```go
func (lbs *LoginBackoffStore) RecordFailedAttempt(ip, username string) (locked bool, lockedUntil int64, attempts int64, err error)
func (lbs *LoginBackoffStore) RecordSuccess(ip, username string) error
func (lbs *LoginBackoffStore) CheckBlocked(ip, username string) (blocked bool, lockedUntil int64, err error)
func GetClientIP(r *http.Request) string // X-Forwarded-For, X-Real-IP, RemoteAddr
```

### 3.2 Rate Limiter Middleware
**File:** `internal/api/rate_limit_middleware.go`

**Configuration (via AuthConfig):**
- Login: 5 requests/minute per IP
- Register: 3 requests/minute per IP
- PIN Verify: 10 requests/minute per user

**Implementation:**
```go
func RateLimitMiddleware(interval time.Duration, burst int, excludedPaths ...string) func(http.Handler) http.Handler
```

**Usage:**
```go
// Applied to auth routes in main.go
mux.Handle("/api/auth/login", RateLimitMiddleware(1*time.Minute, cfg.Auth.RateLimitLogin, "/api/auth/login")(http.HandlerFunc(authService.HandleLogin)))
```

### 3.3 Registration Flow
**Files:** `internal/auth/handlers.go` (HandleRegister), `dashboard/pages/register.html`, `dashboard/assets/js/register.js`

**Flow:**
1. Admin creates invite token via `/api/admin/invites` (POST with expires_in_days, role)
2. User visits `/register`, enters invite token + username + password
3. POST `/api/auth/register` validates invite (not expired, not revoked, not used)
4. Creates user with 'operator' role, marks invite as used
5. Returns JWT tokens immediately (auto-login)
6. Redirects to `/dashboard`

### 3.4 Config Integration (AuthConfig)
**File:** `internal/config/config.go`

```go
type AuthConfig struct {
    JWTSecret           string `json:"jwt_secret"`
    AccessTokenTTL      int    `json:"access_token_ttl"`      // seconds (default 900)
    RefreshTokenTTL     int    `json:"refresh_token_ttl"`     // seconds (default 604800)
    BcryptCost          int    `json:"bcrypt_cost"`           // default 12
    PINLength           int    `json:"pin_length"`            // default 8
    MaxFailedAttempts   int    `json:"max_failed_attempts"`   // default 3
    LockoutSchedule     []int  `json:"lockout_schedule"`      // [600, 1800, 3600, 7200, 14400, 28800, 57600, 86400]
    RateLimitLogin      int    `json:"rate_limit_login"`      // default 5
    RateLimitRegister   int    `json:"rate_limit_register"`   // default 3
    RateLimitPINVerify  int    `json:"rate_limit_pin_verify"` // default 10
}
```

**Integration in main.go:**
```go
cfg := config.Load(*dataDir)
authService := auth.NewAuthService(authStore, &cfg.Auth)
```

### 3.5 WebSocket Auth Middleware
**File:** `internal/api/ws_auth.go`

```go
func UpgradeWithAuth(jwtSecret string, w http.ResponseWriter, r *http.Request, handler func(*websocket.Conn)) error
```

- Extracts token from query param `?token=` or `Authorization: Bearer` header
- Validates before WebSocket upgrade
- Ready for `/api/chat/stream` protection

### 3.6 System Log Aggregation
**File:** `internal/api/log_aggregator.go`

**LogAggregator** collects from:
- Application logs: `paranoidx.log`, `auth.log`, `bridge.log`, `vpn.log`, `tor.log`, `docker.log`
- System logs: `/var/log/syslog`, `/var/log/messages`, `/var/log/auth.log` (filtered for "paranoidx"/"paranoid")

**Features:**
- Parses timestamps (2006/01/02 15:04:05 and RFC3339 formats)
- Level detection: error, warning, info, debug
- Source tagging (paranoidx, auth, bridge, vpn, tor, docker, system)
- Filtering by source, level, limit
- Pagination support

**API Endpoint:**
```
GET /api/admin/system-logs?limit=500&source=paranoidx&level=error
```

### 3.7 Static File Protection
**File:** `cmd/ParanoidX/main.go`

```go
// Dashboard static files require auth
dashboardFS := http.Dir("/home/thomas/ParanoidX/dashboard")
mux.Handle("/dashboard/", authService.RequireAuth(http.StripPrefix("/dashboard/", http.FileServer(dashboardFS))))

// Public pages remain accessible
mux.HandleFunc("/login", serveLogin)
mux.HandleFunc("/register", serveRegister)
mux.HandleFunc("/pin-setup", servePinSetup)
mux.HandleFunc("/unlock", serveUnlock)
```

## Verification Results (All Tests Pass)

```bash
# All 13 comprehensive tests passed:
1. Admin Login → JWT token (expires_in=900s)
2. Health Check → 200
3. Version → "C41-C60"
4. Tokens API → CRUD working
5. Economy Oracle → Silver $29.45
6. ParanoidX Status → Active
7. System Logs → 5+ entries with filtering
8. Dashboard Auth → 200 with token
9. Dashboard No Auth → 401 blocked
10. Login Backoff → 3 attempts → lockout working
11. Rate Limiter → 429 after burst
12. Registration Flow → invite → register → login
13. Public Pages → /login, /register, /pin-setup, /unlock all accessible
```

## Git History (Pushed to USB Remote)
```
b9261ff RC Complete: All features
f30bf27 Static file protection: /dashboard/ auth
dfe8340 System log aggregation: LogAggregator
4e47bc3 Config.yaml integration: AuthConfig
09ab5e0 WebSocket auth middleware
f1ec617 Fix: /register static page route
9d74db1 Phase 3: Login backoff + Rate limiter + Register
8e615ed RC: Complete auth + dashboard + API
1fcbec9 Phase 2 fix: PIN status during lockout, RequireAuth middleware
806fe9e Phase 2: Dashboard UI + Auth integration
```

## Binary
```bash
/home/thomas/bin/ParanoidX  # 11MB stripped, runs on :8080
```

## Next Phase (Phase 5 - Optional Polish)
- Module Logging Integration (bridge/VPN/Tor/Docker → audit_logs)
- Integration Tests (end-to-end coverage)
- Documentation (API docs, deployment guide, config reference)