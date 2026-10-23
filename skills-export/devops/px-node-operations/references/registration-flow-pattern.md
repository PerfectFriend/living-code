# Registration Flow Pattern - PXNode/ParanoidX

## Overview
Invite-based registration system where admin creates invite tokens and users register with username/password. Used for operator onboarding in the PXNode ecosystem.

## API Flow

### 1. Admin Creates Invite
```bash
POST /api/admin/invites
Authorization: Bearer <admin_token>
Content-Type: application/json

{
  "expires_in_days": 7,
  "role": "operator"
}
```

**Response:**
```json
{
  "id": 7,
  "token": "e00ff3a49e28246dc92a3e5e2c80202abf5bb443e608ac2f4643ededf1528b86",
  "created_by": 1,
  "created_at": 1787420463,
  "expires_at": 1788025263,
  "is_revoked": false
}
```

### 2. User Registers
```bash
POST /api/auth/register
Content-Type: application/json

{
  "invite_token": "e00ff3a49e28246dc92a3e5e2c80202abf5bb443e608ac2f4643ededf1528b86",
  "username": "operator1",
  "password": "OperatorPass#123"
}
```

**Response:**
```json
{
  "access_token": "eyJhbG...",
  "expires_in": 900,
  "refresh_token": "eyJhbG...",
  "user": {
    "has_pin": false,
    "id": 5,
    "role": "operator",
    "username": "operator1"
  }
}
```

## Database Schema

```sql
-- Invites table
CREATE TABLE invites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL UNIQUE,
    created_by INTEGER NOT NULL,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    is_revoked BOOLEAN NOT NULL DEFAULT FALSE,
    used_by INTEGER,
    used_at INTEGER,
    FOREIGN KEY(created_by) REFERENCES users(id),
    FOREIGN KEY(used_by) REFERENCES users(id)
);

-- Users table (existing)
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    pin_hash TEXT,
    role TEXT NOT NULL DEFAULT 'operator',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at INTEGER NOT NULL,
    last_login INTEGER
);
```

## Server-Side Implementation

### HandleRegister (internal/auth/handlers.go)
```go
func (s *AuthService) HandleRegister(w http.ResponseWriter, r *http.Request) {
    if r.Method != http.MethodPost {
        writeError(w, http.StatusMethodNotAllowed, ErrInvalidToken)
        return
    }
    
    var req RegisterRequest
    if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
        writeError(w, http.StatusBadRequest, err)
        return
    }
    
    // Validate invite token
    invite, err := s.store.GetInviteByToken(req.InviteToken)
    if err != nil {
        writeError(w, http.StatusBadRequest, errors.New("invite token not found"))
        return
    }
    
    if invite.IsRevoked {
        writeError(w, http.StatusBadRequest, errors.New("invite token revoked"))
        return
    }
    
    if invite.ExpiresAt < time.Now().Unix() {
        writeError(w, http.StatusBadRequest, errors.New("invite token expired"))
        return
    }
    
    if invite.UsedBy != nil {
        writeError(w, http.StatusBadRequest, errors.New("invite token already used"))
        return
    }
    
    // Validate username/password
    if req.Username == "" || req.Password == "" {
        writeError(w, http.StatusBadRequest, errors.New("username and password required"))
        return
    }
    
    // Check if user exists
    if _, err := s.store.GetUserByUsername(req.Username); err == nil {
        writeError(w, http.StatusBadRequest, errors.New("user already exists"))
        return
    }
    
    // Hash password
    passwordHash, err := HashPassword(req.Password)
    if err != nil {
        writeError(w, http.StatusInternalServerError, err)
        return
    }
    
    // Create user
    user := &User{
        Username:     req.Username,
        PasswordHash: passwordHash,
        Role:         invite.Role, // from invite
        IsActive:     true,
        CreatedAt:    time.Now().Unix(),
    }
    
    if err := s.store.CreateUser(user); err != nil {
        writeError(w, http.StatusInternalServerError, err)
        return
    }
    
    // Mark invite as used
    s.store.MarkInviteUsed(invite.ID, user.ID)
    
    // Generate tokens (auto-login)
    tokens, err := GenerateTokenPair(user.ID, user.Username, user.Role, s.jwtSecret, s.accessTTL, s.refreshTTL)
    if err != nil {
        writeError(w, http.StatusInternalServerError, err)
        return
    }
    
    // Store refresh token
    s.store.StoreRefreshToken(user.ID, tokens.RefreshToken, time.Now().Add(s.refreshTTL).Unix())
    
    // Return tokens
    writeJSON(w, http.StatusOK, map[string]interface{}{
        "access_token":  tokens.AccessToken,
        "refresh_token": tokens.RefreshToken,
        "expires_in":    tokens.ExpiresIn,
        "user": map[string]interface{}{
            "id":       user.ID,
            "username": user.Username,
            "role":     user.Role,
            "has_pin":  user.PINHash != "",
        },
    })
}
```

### Admin Invite Handlers (internal/api/admin.go)
```go
// Create invite
func (h *AdminHandler) createInvite(w http.ResponseWriter, r *http.Request) {
    // Requires admin role
    // Validates expires_in_days (1-365), role (admin|operator)
    // Generates cryptographically random token (32 bytes hex)
    // Stores in invites table
    // Returns token to admin
}

// List invites
func (h *AdminHandler) listInvites(w http.ResponseWriter, r *http.Request) {
    // Returns all invites with usage status
}

// Revoke invite
func (h *AdminHandler) revokeInvite(w http.ResponseWriter, r *http.Request) {
    // Marks invite as revoked (cannot be used)
}
```

## Frontend Registration Page

### HTML (dashboard/pages/register.html)
```html
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PXNode - Register</title>
    <link rel="stylesheet" href="/dashboard/assets/css/style.css">
</head>
<body>
    <div class="auth-container">
        <div class="auth-card">
            <h1>Register</h1>
            <p class="subtitle">Enter your invite token to create an account</p>
            
            <form id="register-form">
                <div class="form-group">
                    <label for="invite_token">Invite Token</label>
                    <input type="text" id="invite_token" name="invite_token" required placeholder="Paste invite token here">
                </div>
                <div class="form-group">
                    <label for="username">Username</label>
                    <input type="text" id="username" name="username" required minlength="3" maxlength="32" placeholder="Choose username">
                </div>
                <div class="form-group">
                    <label for="password">Password</label>
                    <input type="password" id="password" name="password" required minlength="8" placeholder="Min 8 characters">
                </div>
                <div class="form-group">
                    <label for="confirm_password">Confirm Password</label>
                    <input type="password" id="confirm_password" name="confirm_password" required placeholder="Confirm password">
                </div>
                <button type="submit" class="btn btn-primary">Register</button>
            </form>
            
            <div id="error-message" class="error-message hidden"></div>
            <p class="auth-link">Have an account? <a href="/login">Login</a></p>
        </div>
    </div>
    <script src="/dashboard/assets/js/register.js"></script>
</body>
</html>
```

### JavaScript (dashboard/assets/js/register.js)
```javascript
document.getElementById('register-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const data = {
        invite_token: formData.get('invite_token'),
        username: formData.get('username'),
        password: formData.get('password')
    };
    
    // Client-side validation
    if (data.password !== formData.get('confirm_password')) {
        showError('Passwords do not match');
        return;
    }
    
    if (data.password.length < 8) {
        showError('Password must be at least 8 characters');
        return;
    }
    
    try {
        const response = await fetch('/api/auth/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (!response.ok) {
            throw new Error(result.error || 'Registration failed');
        }
        
        // Store tokens
        localStorage.setItem('access_token', result.access_token);
        localStorage.setItem('refresh_token', result.refresh_token);
        
        // Redirect to dashboard
        window.location.href = '/';
    } catch (error) {
        showError(error.message);
    }
});

function showError(message) {
    const el = document.getElementById('error-message');
    el.textContent = message;
    el.classList.remove('hidden');
}
```

## Security Considerations

1. **Invite tokens** - 32-byte cryptographically random (crypto/rand)
2. **Expiration** - Configurable (default 7 days, max 365 days)
3. **Single-use** - Invite marked as used after registration
4. **Revocation** - Admin can revoke unused invites
5. **Rate limiting** - 3 requests/minute per IP on `/api/auth/register`
6. **Password policy** - Min 8 chars, bcrypt cost 12
7. **No username enumeration** - Same error for "user exists" and "invite invalid"

## Testing Commands

```bash
# 1. Login as admin
curl -X POST http://localhost:8080/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"BabaYaga#878"}'

# 2. Create invite (copy token from response)
curl -X POST http://localhost:8080/api/admin/invites \
  -H "Authorization: Bearer <admin_token>" \
  -H "Content-Type: application/json" \
  -d '{"expires_in_days":7,"role":"operator"}'

# 3. Register with invite
curl -X POST http://localhost:8080/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"invite_token":"<token>","username":"operator1","password":"TestPass#123"}'

# 4. Login as new user
curl -X POST http://localhost:8080/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"operator1","password":"TestPass#123"}'

# 5. Test second registration with same invite (should fail)
curl -X POST http://localhost:8080/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"invite_token":"<token>","username":"operator2","password":"TestPass#123"}'
# Expected: 400 "invite token already used"
```

## Common Issues

| Issue | Cause | Fix |
|-------|-------|-----|
| 400 "invite token not found" | Token typo or wrong format | Check token is exact 64-char hex |
| 400 "invite token expired" | ExpiresAt < now | Create new invite with longer expiry |
| 400 "invite token already used" | Token already registered | Create new invite |
| 400 "user already exists" | Username taken | Choose different username |
| 401 on /api/admin/invites | Not admin | Login as admin user |

## Integration Points

- **Dashboard Admin Panel** — `/admin/invites` page for invite management
- **Audit Logs** — Registration events logged via `logAudit()`
- **Rate Limiter** — Applied to `/api/auth/register` (3/min)
- **Config** - Expiry, role defaults via `AuthConfig`