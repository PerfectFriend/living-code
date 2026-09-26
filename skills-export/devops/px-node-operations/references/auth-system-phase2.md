# PXNode Authentication System - Phase 2 Implementation Notes

## Overview
This reference documents the complete authentication system implemented in Phase 2 of the PXNode evolution, including JWT tokens, PIN with exponential backoff, invite-based registration, and role-based access control.

## Auth Architecture

### Core Components
| File | Purpose |
|------|---------|
| `internal/auth/auth.go` | Middleware: `RequireAuth`, `RequireAdmin`, `OptionalAuth`, session lock check |
| `internal/auth/handlers.go` | All HTTP handlers: login, register, PIN, invites, users, audit |
| `internal/auth/store.go` | SQLite: users, invites, audit_logs, pin_attempts, session_locks |
| `internal/auth/password.go` | bcrypt hash/verify |
| `internal/auth/jwt.go` | JWT encode/decode with claims |
| `internal/auth/pin.go` | PIN logic with exponential backoff |

### JWT Token System
- **Access token**: 15 minutes TTL
- **Refresh token**: 7 days TTL
- **Secret**: Auto-generated on first run, stored in `$DATA_DIR/jwt_secret`
- **Claims**: UserID, Username, Role, IssuedAt, ExpiresAt

### PIN System with Exponential Backoff
```
Attempt 1-3:  10 min lockout
Attempt 4:    30 min lockout
Attempt 5:    1 hour lockout
Attempt 6+:   Exponential (2h, 4h, 8h, 16h...)
Total 15 failures: PIN destroyed, session terminated
```

### Invite-Based Registration
- Admin creates invite tokens via `POST /api/admin/invites`
- Invite contains: token, note, expires_at, created_by
- Operator registers with: username, password, invite_token
- Invite marked as used on successful registration

### Role-Based Access
| Role | Permissions |
|------|-------------|
| `admin` | All endpoints, user/invite management, audit logs, stats |
| `operator` | Own profile, own audit logs, PIN management |

## API Endpoints (All Tested)

### Public Auth
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/auth/login` | POST | Username/password → access+refresh tokens |
| `/api/auth/register` | POST | Register with admin invite token |
| `/api/auth/refresh` | POST | Refresh access token |
| `/api/auth/logout` | POST | Revoke refresh token |

### Protected Auth (RequireAuth)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/auth/check` | GET | Validate session |
| `/api/auth/pin/set` | POST | Create 8-digit PIN (requires password) |
| `/api/auth/pin/verify` | POST | Verify PIN to unlock session |
| `/api/auth/pin/change` | POST | Change PIN (requires old PIN) |
| `/api/auth/pin/remove` | POST | Remove PIN |
| `/api/auth/pin/status` | GET | Check PIN state |
| `/api/auth/session/lock` | POST | Manual session lock |

### Admin (RequireAdmin)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/admin/invites` | POST | Create invite tokens |
| `/api/admin/invites` | GET | List invites with pagination |
| `/api/admin/invites` | DELETE | Revoke invite |
| `/api/admin/users` | GET | List users |
| `/api/admin/users` | PATCH | Update user (role, active) |
| `/api/admin/users` | DELETE | Delete user |
| `/api/admin/audit-logs` | GET | System-wide audit logs |
| `/api/admin/system-logs` | GET | System log aggregation |
| `/api/admin/stats` | GET | System statistics |

### User (RequireAuth)
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/user/audit-logs` | GET | User's own audit logs |
| `/api/user/profile` | GET | User profile |

## Integration Pattern in main.go

```go
// Auth store initialized at startup
authDBPath := filepath.Join(*dataDir, "auth.db")
authStore, _ := auth.NewAuthStore(authDBPath)

jwtSecretPath := filepath.Join(*dataDir, "jwt_secret")
jwtSecret, _ := loadOrGenerateJWTSecret(jwtSecretPath)

authService := auth.NewAuthService(authStore, jwtSecret, 15*time.Minute, 7*24*time.Hour)

// Create wrapped handler with auth
wrappedHandler := createAuthHandler(apiHandler, authService, *dataDir)
server := &http.Server{Addr: *listenAddr, Handler: wrappedHandler}
```

### createAuthHandler - Complete Route Registration

```go
func createAuthHandler(apiHandler http.Handler, authService *auth.AuthService, dataDir string) http.Handler {
    mux := http.NewServeMux()
    
    // Public dashboard routes (no auth required)
    mux.HandleFunc("/login", serveFile(dataDir, "login.html"))
    mux.HandleFunc("/pin-setup", serveFile(dataDir, "pin-setup.html"))
    mux.HandleFunc("/unlock", serveFile(dataDir, "unlock.html"))
    
    // Dashboard static files
    mux.Handle("/dashboard/", http.StripPrefix("/dashboard/", 
        http.FileServer(http.Dir("/home/thomas/ParanoidX/dashboard"))))
    
    // Public auth routes
    mux.HandleFunc("/api/auth/login", authService.HandleLogin)
    mux.HandleFunc("/api/auth/register", authService.HandleRegister)
    mux.HandleFunc("/api/auth/refresh", authService.HandleRefresh)
    mux.HandleFunc("/api/auth/logout", authService.HandleLogout)
    mux.Handle("/api/auth/check", authService.RequireAuth(
        http.HandlerFunc(authService.HandleCheckAuth)))
    
    // PIN routes (require auth)
    mux.Handle("/api/auth/pin/set", authService.RequireAuth(
        http.HandlerFunc(authService.HandlePINSet)))
    mux.Handle("/api/auth/pin/verify", authService.RequireAuth(
        http.HandlerFunc(authService.HandlePINVerify)))  // Allowed during lockout
    mux.Handle("/api/auth/pin/change", authService.RequireAuth(
        http.HandlerFunc(authService.HandlePINChange)))
    mux.Handle("/api/auth/pin/remove", authService.RequireAuth(
        http.HandlerFunc(authService.HandlePINRemove)))
    mux.Handle("/api/auth/pin/status", authService.RequireAuth(
        http.HandlerFunc(authService.HandlePINStatus)))  // Allowed during lockout
    mux.Handle("/api/auth/session/lock", authService.RequireAuth(
        http.HandlerFunc(authService.HandleSessionLock)))
    
    // Admin routes (require admin)
    mux.Handle("/api/admin/invites", authService.RequireAdmin(...))
    mux.Handle("/api/admin/users", authService.RequireAdmin(...))
    mux.Handle("/api/admin/audit-logs", authService.RequireAdmin(...))
    mux.Handle("/api/admin/system-logs", authService.RequireAdmin(...))
    mux.Handle("/api/admin/stats", authService.RequireAdmin(...))
    
    // User routes (require auth)
    mux.Handle("/api/user/profile", authService.RequireAuth(...))
    mux.Handle("/api/user/audit-logs", authService.RequireAuth(...))
    
    // Protected API routes
    protectedAPI := authService.RequireAuth(apiHandler)
    mux.Handle("/api/", protectedAPI)
    
    // Root with OptionalAuth
    mux.Handle("/", authService.OptionalAuth(http.HandlerFunc(func(w, r) {
        if isDashboardRoute(r.URL.Path) {
            if user, ok := authService.GetUserFromContext(r.Context()); ok {
                http.ServeFile(w, r, filepath.Join(dataDir, "dashboard.html"))
            } else {
                http.ServeFile(w, r, filepath.Join(dataDir, "login.html"))
            }
        } else {
            http.NotFound(w, r)
        }
    })))
    
    return mux
}
```

## Critical Fix: Session Lock & PIN Endpoints

The `RequireAuth` middleware originally blocked ALL requests when session was locked. Fixed to allow PIN verify/status:

```go
// In RequireAuth middleware - allow PIN verify/status during lockout
if user.PINHash != "" && r.URL.Path != "/api/auth/pin/verify" && r.URL.Path != "/api/auth/pin/status" {
    locked, lockedUntil, _, _ := s.store.GetPINAttempts(user.ID)
    if lockedUntil > time.Now().Unix() && locked >= MaxPINAttempts {
        http.Error(w, "Session locked", http.StatusLocked)
        return
    }
}
```

This allows:
- User can check PIN status (`/api/auth/pin/status`) while locked
- User can unlock session via PIN verify (`/api/auth/pin/verify`) while locked
- All other endpoints return 423 Locked

## Dashboard Pages Created

| Page | Path | Purpose |
|------|------|---------|
| Login | `/login` | Username/password form |
| PIN Setup | `/pin-setup` | Create 8-digit PIN with password confirm |
| Unlock | `/unlock` | PIN entry for locked session |
| Dashboard | `/` | Stats, services, system info |
| Transport | `/transport` | Protocol status, onion services, traffic |
| Wallet | `/wallet` | Silver price, tokens, external wallets |
| Logs | `/logs` | Unified log viewer with filters |
| Invites | `/invites` | Admin: create/list/revoke invites |
| Users | `/users` | Admin: list/update/delete users |
| Audit | `/audit` | Admin: system audit logs |
| Settings | `/settings` | System config tabs |

## USB Git Workflow

```bash
# Commit
git add -A && git commit -m "Phase 2: Dashboard UI + Auth integration"

# Push to USB
git push usb master
```

## Verification Commands

```bash
# Build
go build -ldflags="-s -w" -o ~/bin/ParanoidX ./cmd/ParanoidX

# Test auth flow
curl -X POST http://localhost:8080/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"BabaYaga#878"}'

TOKEN=...
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/auth/check
curl -H "Authorization: Bearer $TOKEN" http://localhost:8080/api/admin/stats
```

## Session Summary
- **Date**: 2026-08-22
- **Commits**: 806fe9e (Phase 2), 1fcbec9 (Lock fix)
- **Files created**: 25 (15 dashboard pages, 6 auth files, 1 evolution plan)
- **All endpoints tested and working**