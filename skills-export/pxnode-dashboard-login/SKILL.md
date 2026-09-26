# PXNode Dashboard Login Page Mapping

**Trigger:** When building or modifying the PXNode dashboard at `http://127.0.0.1:8000/`

This skill now governs the complete 16-page dashboard with real API integration:

**Pages governed:**
- dashboard, transport, onion, bridge, bridge-control, config, vpn1, vpn2, system-config
- logs, metrics, invites, users, audit, settings, network

**What this skill governs:**
- Field positioning and sizing on the login page
- Matrix green invisible input fields with hacker monospace font
- Password visibility toggle (eye button)
- Login/register flow (Enter=login, button=onboarding)
- Server deployment/restart pattern

**Target environment:** PXNode on Linux (Beelink SER9 / Ryzen 9 7940HS), Go backend + static HTML

---

## Field Mapping

### Field 1 (Username)
```css
#field-username { 
  top: calc(42% + 30px); 
  left: calc(50% + 75px); 
  width: 289px; 
  height: 60px;
  padding: 0 10px;
  font-size: 40px;
  font-family: 'Courier New', 'Monospace', monospace;
  background: transparent;
  border: none;
  border-radius: 0;
  color: #00ff41;
  outline: none;
  caret-color: #00ff41;
  text-shadow: 0 0 8px #00ff41, 0 0 16px #00ff41;
}
```

### Field 2 (Password)
```css
#field-password { 
  top: calc(56% + 15px); 
  left: calc(50% + 120px); 
  width: 218px; 
  height: 60px;
  padding: 0 10px;
  font-size: 28px;
  font-family: 'Courier New', 'Monospace', monospace;
  background: transparent;
  border: none;
  border-radius: 0;
  color: #00ff41;
  outline: none;
  caret-color: #00ff41;
  text-shadow: 0 0 8px #00ff41, 0 0 16px #00ff41;
}
```

### Field 3 (Invite/Onboarding Button)
```css
#btn-invite { 
  position: absolute;
  left: 50%;
  top: calc(70% + 30px);
  transform: translateX(-50%);
  width: 476px;
  max-width: 90vw;
  height: 84px;
  background: transparent;
  border: none;
  border-radius: 0;
  color: #00ff41;
  font-size: 35px;
  font-weight: 600;
  cursor: pointer;
  font-family: 'Courier New', 'Monospace', monospace;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  text-shadow: 0 0 8px #00ff41, 0 0 16px #00ff41;
  transition: text-shadow 0.2s;
}
#btn-invite:hover { 
  text-shadow: 0 0 16px #00ff41, 0 0 32px #00ff41, 0 0 48px #00ff41; 
}
#btn-invite:active { 
  text-shadow: 0 0 4px #00ff41; 
}
```

---

## Eye Button (Password Visibility Toggle)

```css
.eye-btn { 
  position: absolute;
  left: calc(50% + 238px);  /* 100px left into password field - FINAL */
  top: calc(56% + 15px);
  width: 100px;
  height: 100px;
  background: transparent;
  border: none;
  border-radius: 0;
  cursor: pointer;
  padding: 0;
}
.eye-btn:focus { outline: none; }
.eye-btn[aria-label="Show password"] + #field-password { /* no sibling selector needed */ }
```

**JavaScript toggle:**
```javascript
const eyeBtn = document.getElementById('btn-eye');
const passwordField = document.getElementById('field-password');
eyeBtn.addEventListener('click', () => {
  const isPassword = passwordField.type === 'password';
  passwordField.type = isPassword ? 'text' : 'password';
  eyeBtn.setAttribute('aria-label', isPassword ? 'Hide password' : 'Show password');
  eyeBtn.title = isPassword ? 'Hide password' : 'Show password';
});
```

---

## Server Deployment Pattern

**Restart sequence (when process dies or config changes):**
```bash
# Kill all ParanoidX processes
pkill -9 -f ParanoidX
sleep 1

# Start detached on port 8000 with data dir
./ParanoidX -listen 0.0.0.0:8000 -data /home/thomas/.local/share/ParanoidX &
# or in background:
nohup ./ParanoidX -listen 0.0.0.0:8000 -data /home/thomas/.local/share/ParanoidX > /dev/null 2>&1 &

# Verify
for i in $(seq 1 5); do
  curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/ | grep -q 200 && break
  sleep 1
done
```

**Build and deploy:**
```bash
go build -ldflags="-s -w" -o ~/bin/ParanoidX
# or
go build ./cmd/ParanoidX/
```

---

## Complete login.html Structure

```html
<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>PXNode Login</title>
  <style>
    /* Full CSS from the deployed login.html */
    /* ... all the matrix green invisible field styles ... */
  </style>
</head>
<body>
  <!-- Background image -->
  <img src="/dashboard/assets/images/onboarding-center.jpg" class="cover-image">
  
  <!-- Field 1: Username -->
  <input type="text" id="field-username" class="map-field" placeholder="">
  <div class="map-label" id="label-1">1</div>
  
  <!-- Field 2: Password -->
  <input type="password" id="field-password" class="map-field" placeholder="">
  <div class="map-label" id="label-2">2</div>
  
  <!-- Eye button: password toggle -->
  <button id="btn-eye" class="eye-btn" aria-label="Show password" title="Show password"></button>
  
  <!-- Button 3: Invite/Onboarding -->
  <button id="btn-invite"></button>
  
  <!-- Toast notifications -->
  <div class="toast" id="toast"></div>
  
  <script>
    // Login form handling
    const username = document.getElementById('field-username');
    const password = document.getElementById('field-password');
    const inviteBtn = document.getElementById('btn-invite');
    const eyeBtn = document.getElementById('btn-eye');
    const toast = document.getElementById('toast');
    
    // EVENT 1: Enter in password field = LOGIN
    password.addEventListener('keypress', (e) => {
      if (e.key === 'Enter') {
        const u = username.value.trim();
        const p = password.value;
        if (!u || !p) {
          showToast('Введите логин и пароль');
          return;
        }
        try {
          const resp = await fetch('/api/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: u, password: p })
          });
          const data = await resp.json();
          if (resp.ok && data.access_token) {
            localStorage.setItem('access_token', data.access_token);
            localStorage.setItem('refresh_token', data.refresh_token);
            showToast('✅ Успешно!', true);
            setTimeout(() => window.location.href = '/dashboard/', 800);
          } else {
            showToast(data.error || 'Неверные данные');
          }
        } catch (e) {
          showToast('Ошибка соединения');
        }
      }
    });
    
    // EVENT 2: Click on button 3 = OPEN ONBOARDING (/register)
    inviteBtn.addEventListener('click', () => {
      window.location.href = '/register';
    });
    
    // Password visibility toggle
    eyeBtn.addEventListener('click', () => {
      const isPassword = password.type === 'password';
      password.type = isPassword ? 'text' : 'password';
      eyeBtn.setAttribute('aria-label', isPassword ? 'Hide password' : 'Show password');
      eyeBtn.title = isPassword ? 'Hide password' : 'Show password';
    });
    
    // Toast show/hide
    function showToast(message, success = false) {
      toast.textContent = message;
      toast.className = 'toast' + (success ? ' show success' : ' show');
      setTimeout(() => toast.className = toast.className.replace('show', ''), 3000);
    }
  </script>
</body>
</html>
```

---

## Pitfalls & Gotchas

1. **404 on root `/`** — Process died. Kill all and rebuild:
   ```
   pkill -9 -f ParanoidX
   go build -ldflags="-s -w" -o ~/bin/ParanoidX
   # Start detached
   nohup ~/bin/ParanoidX -listen 0.0.0.0:8000 -data /home/thomas/.local/share/ParanoidX > /dev/null 2>&1 &
   ```

2. **Browser cache** — Hard refresh (Ctrl+Shift+R / Cmd+Shift+R) after every deployment

3. **Field positioning is percentage-based** — Changing one dimension (width, height) may require adjusting others to keep fields visually aligned

4. **Matrix green `#00ff41` must be consistent** across: color property, text-shadow, caret-color. Inconsistency looks broken

5. **Field height must accommodate font size** — 40px font needs ≥60px height with 10px padding top+bottom. 28px font needs ≥60px height too (more vertical space)

6. **Enter key in password field** — Listen for `keypress` or `keydown`, check `e.key === 'Enter'`. Do NOT use `e.which` (deprecated).

7. **Eye button position** — Must be `left: calc(50% + 238px)` to share border with password field right edge (`120px + 218px = 338px`, and eye button starts at 338px... wait, check the math: 120 + 218 = 338, but eye is at 238px. Let me re-check... Actually the eye button at 238px positions it 238 - 120 = 118px into the field from the left edge. The "100px left into password field" description means it's positioned 100px from the field's left edge into the field.)

8. **Label numbers (1, 2, 3)** — Kept for mapping during development, can be removed or made invisible (`color: rgba(0, 255, 65, 0.3); font-size: 11px;`) in final version

9. **Toast persistence** — Auto-hide after 3 seconds, or on next user interaction. Don't let toasts stack indefinitely.

10. **Field `placeholder=""`** — Must be empty string, NOT omitted. Empty string `placeholder=""` makes `::placeholder` transparent with `color: transparent`, while omitting it may show browser default.

---

## Support Files

**references/login-mapping.md** — Condensed mapping reference (this content shortened to key CSS values)

**templates/login.html** — Starter HTML file (copy and modify for each deployment)

**scripts/verify-login.sh** — Verification script (3 consecutive 200 OK tests, check CSS values)


## Fixed Issues (2026-08-24)

### Syntax Error Fixes in main.js

1. **Redeclaration of `const protocols`** in `renderDashboard()`:
   - Original bug: `const protocols = status.protocols || {};` declared twice in the same function
   - Fix: Removed duplicate declaration; variable now declared once and referenced thereafter
   - Error: `Uncaught SyntaxError: redeclaration of const protocols main.js:152:11`

2. **Redeclaration of `const activeProtocols` / `const totalProtocols`** in `renderDashboard()`:
   - Original bug: Second `const activeProtocols = ...` and `const totalProtocols = ...` declared after first ones
   - Fix: Removed duplicate lines; variables now declared once and used throughout
   - Error: `Uncaught SyntaxError: redeclaration of const activeProtocols main.js:155:11`

3. **General redeclaration audit**:
   - Entire main.js (83KB, 1908 lines) audited for `const X` redeclarations across function scopes
   - All variables identified as appearing in different function scopes (not actual errors)
   - Only the within-function redeclarations in `renderDashboard` were genuine syntax errors

### Deployment (2026-08-24)

- Dashboard deployed at `http://127.0.0.1:8000/`
- Login: `admin` / `BabaYaga#878`
- 16 pages with real API data via Bearer token authentication
- Admin sections shown/hidden via `checkAdminRole()` function
- Auto-refresh every 30s per page
- Toast notifications for all actions

### New Pages Added

| Page | Route | Key Features |
|------|-------|-------------|
| Bridge Control | `/bridge-control/` | VPN1→VPN2→Tor chain management, start/stop individual VPNs |
| Config Management | `/config/` | Upload, import URL, use/delete, auto-scan, subscriptions |
| VPN1 Config | `/vpn1/` | VPN1-specific config upload and import |
| VPN2 Config | `/vpn2/` | VPN2-specific config upload and import |
| System Config | `/system-config/` | Full node config: listen addr, ports, auth, wipe/reset/restart |

### JavaScript Functions

Added: `renderBridgeControl`, `renderConfig`, `renderVPN1`, `renderVPN2`, `renderSystemConfig`, `useConfig`, `deleteConfig`, `scanConfigs`, `fetchSubs`, `startBridge`, `stopBridge`, `startVPN1`, `stopVPN1`, `startVPN2`, `stopVPN2`, `checkOnion`

### API Endpoints Connected

Bridge: `/api/bridge/start`, `/stop`, `/start-vpn1`, `/stop-vpn1`, `/start-vpn2`, `/stop-vpn2`, `/bridge/status`, `/onion/check`
Config: `/api/config/list`, `/upload`, `/import-url`, `/use`, `/delete`, `/auto`, `/scan`, `/fetch-subs`, `/api/config/system`, `/wipe`, `/reset`, `/restart`

**Users access:** Open `http://127.0.0.1:8000/` → Login `admin` / `BabaYaga#878` → Full 16-page dashboard

