# Background-Image Login Page Pattern (PXNode)

## Overview
Minimal login page where the **entire page is a single background image** (the design), with input fields and buttons absolutely positioned on top at exact coordinates matching the design.

## Implementation

### HTML Structure (`dashboard/pages/login.html`)
```html
<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>PXNode • Вход</title>
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    html, body { height: 100%; width: 100%; overflow: hidden; }
    body {
      background: url('/dashboard/assets/images/onboarding-center.jpg') center center / cover no-repeat;
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }
    .input-field {
      position: absolute;
      left: 50%;
      transform: translateX(-50%);
      width: 320px;
      max-width: 90vw;
      padding: 16px 20px;
      background: rgba(10, 26, 10, 0.85);
      border: 1px solid rgba(0, 255, 136, 0.3);
      border-radius: 8px;
      color: #e8f0f8;
      font-size: 16px;
      outline: none;
      backdrop-filter: blur(10px);
    }
    .input-field:focus {
      border-color: #00ff88;
      box-shadow: 0 0 0 3px rgba(0, 255, 136, 0.2);
    }
    #field-username { top: 42%; }
    #field-password { top: 55%; }
    .btn-invite {
      position: absolute;
      left: 50%;
      top: 70%;
      transform: translateX(-50%);
      width: 320px;
      max-width: 90vw;
      padding: 14px 20px;
      background: transparent;
      border: 1px solid rgba(0, 212, 255, 0.5);
      border-radius: 8px;
      color: #00d4ff;
      font-size: 14px;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.1em;
      cursor: pointer;
      transition: all 0.2s;
    }
    .btn-invite:hover {
      background: rgba(0, 212, 255, 0.1);
      border-color: #00d4ff;
      color: #00ffff;
    }
    .toast { /* ... */ }
  </style>
</head>
<body>
  <input type="text" id="field-username" class="input-field" placeholder="" autocomplete="username">
  <input type="password" id="field-password" class="input-field" placeholder="" autocomplete="current-password">
  <button class="btn-invite" id="btn-invite">ПО ИНВАЙТУ</button>
  <div class="toast" id="toast"></div>
  <script>/* Enter in password = login, invite button -> /register */</script>
</body>
</html>
```

### Key Requirements
1. **No labels, no placeholders** — `placeholder=""` on both fields
2. **Background image is the design** — `background: url(...) center center / cover no-repeat`
3. **Fields positioned by percentage** — `top: 42%`, `top: 55%`, `top: 70%` from top
4. **Enter in password = login** — `keypress` listener on password field
5. **Invite button navigates** — `window.location.href = '/register'`
6. **API call on login** — `POST /api/auth/login` → store tokens → redirect to `/dashboard/`

### Server Configuration (Go)
```go
// Root handler serves login.html from dataDir ROOT (not pages/ subdirectory)
if r.URL.Path == "/" || r.URL.Path == "/login" {
    http.ServeFile(w, r, filepath.Join(dataDir, "login.html"))
    return
}
```

**Critical**: `filepath.Join(dataDir, "login.html")` — NOT `pages/login.html`

### Data Directory Structure
```
~/.local/share/ParanoidX/
├── login.html                    ← Served at root "/" (this file)
├── dashboard.html                ← Served after auth
├── assets/
│   ├── css/main.css
│   ├── js/*.js
│   └── images/onboarding-center.jpg  ← Background image (629KB)
└── pages/
    └── register.html             ← Separate page for invite registration
```

### Flow
```
User opens http://127.0.0.1:8000/
  → Sees background image with 2 fields + "ПО ИНВАЙТУ" button
  → Enters username + password → presses Enter
  → POST /api/auth/login → JWT tokens stored in localStorage
  → Redirect to /dashboard/ (serves dashboard.html)
  
  OR clicks "ПО ИНВАЙТУ"
  → Navigate to /register (separate page, will have its own design)
  → Enter invite token + credentials → POST /api/auth/register
  → Auto-login → /dashboard/
```

### Common Pitfalls

| Issue | Fix |
|-------|-----|
| 404 at root `/` | Server process died — restart with `./ParanoidX -listen 0.0.0.0:8000 -data ~/.local/share/ParanoidX` |
| Image 404 | Ensure image at `dashboard/assets/images/onboarding-center.jpg` AND copied to dataDir |
| Old login page served | Check `dataDir/login.html` exists (root), not just `dataDir/pages/login.html` |
| Wrong port | User expects 8000, not 8080 — use `-listen 0.0.0.0:8000` |
| Fields not aligned | Adjust `top: XX%` percentages to match design image |

### Verification Commands
```bash
# Test root serves login page
curl http://127.0.0.1:8000/ | grep -c "onboarding-center"

# Test image loads
curl -I http://127.0.0.1:8000/dashboard/assets/images/onboarding-center.jpg

# Full auth flow
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"BabaYaga#878"}' | jq -r .access_token)
curl -H "Authorization: Bearer $TOKEN" http://127.0.0.1:8000/dashboard/
```

### Related References
- `references/auth-flow-fixes-2026-08-23.md` — Auth flow evolution
- `references/onboarding-login-redesign-2026-08-23.md` — Previous login redesign
- `references/branding-auth-dashboard-fixes-2026-08-23.md` — Complete rebranding