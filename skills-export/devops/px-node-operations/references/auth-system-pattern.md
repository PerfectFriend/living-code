# Auth System Pattern — PXNode JWT with Invite-Based Registration

## Overview
Complete authentication system for PXNode dashboard with:
- JWT access/refresh tokens (15min / 7d)
- bcrypt password hashing
- Invite-token registration (admin creates, user redeems)
- Role-based access (admin/operator)
- OptionalAuth for root routes (serves dashboard or login)
- Middleware: RequireAuth (strict) + OptionalAuth (route-aware)

## Database Schema (SQLite)

### users table
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'operator',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_login DATETIME,
    is_active BOOLEAN DEFAULT 1
);
-- Seed: admin / bcrypt("BabaYaga#878") / role="admin"
```

### invites table
```sql
CREATE TABLE invites (
    token TEXT PRIMARY KEY,
    description TEXT,
    created_by INTEGER NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME NOT NULL,
    used_by INTEGER,
    used_at DATETIME,
    is_active BOOLEAN DEFAULT 1,
    FOREIGN KEY (created_by) REFERENCES users(id),
    FOREIGN KEY (used_by) REFERENCES users(id)
);
```

## API Endpoints

### Public (no auth)
```
POST /api/auth/login
  Body: {username, password}
  Returns: {user, access_token, refresh_token, expires_in}

POST /api/auth/register
  Body: {username, password, invite_token}
  Returns: {user, access_token, refresh_token, expires_in}

POST /api/auth/refresh
  Body: {refresh_token}
  Returns: {access_token, refresh_token, expires_in}

GET /api/health
GET /api/version
```

### Protected (Bearer token)
```
GET /api/user/profile
GET /api/user/audit-logs

GET /api/admin/invites          (admin only)
POST /api/admin/invites         (admin only) {description, expires_in_hours}
DELETE /api/admin/invites/:token (admin only)

GET /api/admin/users            (admin only)
GET /api/admin/audit-logs       (admin only)
GET /api/admin/stats            (admin only)
```

## Middleware Pattern

```go
// Strict - rejects if no valid token
func (a *AuthService) RequireAuth(next http.Handler) http.Handler {
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        token := extractBearerToken(r)
        if token == "" {
            writeJSON(w, 401, map[string]string{"error": "Authorization required"})
            return
        }
        user, err := a.ValidateToken(token)
        if err != nil {
            writeJSON(w, 401, map[string]string{"error": "Invalid token"})
            return
        }
        ctx := context.WithValue(r.Context(), userContextKey, user)
        next.ServeHTTP(w, r.WithContext(ctx))
    })
}

// Route-aware - allows anonymous but injects user if token present
func (a *AuthService) OptionalAuth(next http.Handler) http.Handler {
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        token := extractBearerToken(r)
        if token != "" {
            if user, err := a.ValidateToken(token); err == nil {
                ctx := context.WithValue(r.Context(), userContextKey, user)
                r = r.WithContext(ctx)
            }
        }
        next.ServeHTTP(w, r)
    })
}

// Admin-only wrapper
func (a *AuthService) RequireAdmin(next http.Handler) http.Handler {
    return a.RequireAuth(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        user := GetUserFromContext(r.Context())
        if user.Role != "admin" {
            writeJSON(w, 403, map[string]string{"error": "Admin required"})
            return
        }
        next.ServeHTTP(w, r)
    }))
}
```

## Root Handler Pattern (Critical)

```go
// Single root handler handles ALL dashboard routes with OptionalAuth
mux.Handle("/", authService.OptionalAuth(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
    // Only handle root and dashboard routes
    if r.URL.Path == "/" || r.URL.Path == "/dashboard" || r.URL.Path == "/dashboard/" {
        user := authService.GetUserFromContext(r.Context())
        if user != nil {
            http.ServeFile(w, r, filepath.Join(dataDir, "dashboard.html"))
        } else {
            http.ServeFile(w, r, filepath.Join(dataDir, "login.html"))
        }
        return
    }
    
    // Login/Register always public
    if r.URL.Path == "/login" {
        http.ServeFile(w, r, filepath.Join(dataDir, "login.html"))
        return
    }
    if r.URL.Path == "/register" {
        http.ServeFile(w, r, filepath.Join(dataDir, "register.html"))
        return
    }
    
    // Static assets
    if strings.HasPrefix(r.URL.Path, "/dashboard/assets/") {
        http.StripPrefix("/dashboard/assets/", http.FileServer(http.Dir(filepath.Join(dataDir, "assets")))).ServeHTTP(w, r)
        return
    }
    
    // Dashboard pages (require auth - checked by JS on client, but server can enforce)
    if strings.HasPrefix(r.URL.Path, "/dashboard/pages/") {
        if user == nil {
            writeJSON(w, 401, map[string]string{"error": "Authentication required"})
            return
        }
        http.StripPrefix("/dashboard/pages/", http.FileServer(http.Dir(filepath.Join(dataDir, "pages")))).ServeHTTP(w, r)
        return
    }
    
    http.NotFound(w, r)
}))
```

## Key Implementation Details

### Token Generation
```go
func (a *AuthService) GenerateTokens(user *User) (accessToken, refreshToken string, err error) {
    // Access: 15 minutes
    accessClaims := jwt.MapClaims{
        "sub": user.ID, "username": user.Username, "role": user.Role,
        "type": "access", "exp": time.Now().Add(15 * time.Minute).Unix(),
    }
    accessToken, err = jwt.NewWithClaims(jwt.SigningMethodHS256, accessClaims).SignedString(a.jwtSecret)
    
    // Refresh: 7 days
    refreshClaims := jwt.MapClaims{
        "sub": user.ID, "type": "refresh", "exp": time.Now().Add(7 * 24 * time.Hour).Unix(),
    }
    refreshToken, err = jwt.NewWithClaims(jwt.SigningMethodHS256, refreshClaims).SignedString(a.jwtSecret)
    return
}
```

### Password Hashing
```go
import "golang.org/x/crypto/bcrypt"

func HashPassword(password string) (string, error) {
    bytes, err := bcrypt.GenerateFromPassword([]byte(password), bcrypt.DefaultCost)
    return string(bytes), err
}

func CheckPassword(password, hash string) bool {
    return bcrypt.CompareHashAndPassword([]byte(hash), []byte(password)) == nil
}
```

### Invite Token Generation
```go
func GenerateInviteToken() string {
    bytes := make([]byte, 16)
    rand.Read(bytes)
    return hex.EncodeToString(bytes) // 32 chars
}
```

## Frontend Integration (login.html/register.js)

### Token Storage
```javascript
localStorage.setItem('access_token', data.access_token);
localStorage.setItem('refresh_token', data.refresh_token);
```

### Auth Header
```javascript
headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${localStorage.getItem('access_token')}`
}
```

### Auto-redirect
```javascript
if (localStorage.getItem('access_token')) {
    window.location.href = '/dashboard/';
}
```

## Common Pitfalls & Fixes

| Pitfall | Fix |
|---------|-----|
| FileServer on `/dashboard/` intercepts root | Remove ALL FileServer handlers for `/dashboard/`. Use root handler with OptionalAuth. |
| Duplicate route registrations | Use single root handler for `/`, `/dashboard`, `/dashboard/` |
| Assets served from wrong dir | Copy `dashboard/*` to `~/.local/share/ParanoidX/` at deploy |
| Refresh token rotation not implemented | Current: same refresh token reused. Future: rotate on each use. |
| Password reset not implemented | Add `/api/auth/forgot-password` and `/api/auth/reset-password` endpoints |

## Verification Checklist
- [ ] Admin login: `admin` / `BabaYaga#878` → JWT
- [ ] Invite creation by admin → valid token
- [ ] Registration with invite → user created, JWT returned
- [ ] User login → JWT, dashboard access
- [ ] Refresh token → new access token
- [ ] Protected endpoints reject without token (401)
- [ ] Non-admin rejected from admin endpoints (403)
- [ ] Root routes serve correct page based on auth state
- [ ] No "Royal" or "simplex" references in any auth page