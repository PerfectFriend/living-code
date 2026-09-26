# Login Page Mapping Pattern — PXNode (2026-08-23)

## Overview
Complete login page redesign for PXNode dashboard with precise visual mapping using semi-transparent red overlays for positioning.

## Key Requirements (from user)

1. **Root `/` serves login page** — no `/login` route, no `/register` route handler in Go
2. **Background image = full-page cover** — user's design contains all visual elements
3. **3 mapped elements** (numbered 1, 2, 3 for user reference):
   - Element 1: Username field — red semi-transparent bg, no border, no label
   - Element 2: Password field — red semi-transparent bg, no border, no label → **Enter = login**
   - Element 3: Button — red semi-transparent bg, no border, no label → **Click = /register**
4. **Pixel-level positioning** — user adjusts by exact px offsets (e.g., "down 20px, right 30px")
5. **Different events handled differently**:
   - `keypress` Enter in password field → `POST /api/auth/login` → dashboard
   - `click` on button 3 → navigate to `/register` (onboarding page)

## HTML Structure (dataDir: `~/.local/share/ParanoidX/login.html`)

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
    /* Mapping overlay fields - semi-transparent red for positioning */
    .map-field {
      position: absolute;
      left: 50%;
      transform: translateX(-50%);
      width: 340px;
      max-width: 90vw;
      padding: 18px 20px;
      background: rgba(255, 51, 85, 0.25);
      border: none;
      border-radius: 0;
      color: #fff;
      font-size: 16px;
      outline: none;
      font-family: inherit;
    }
    .map-field::placeholder { color: rgba(255,255,255,0.6); }
    .map-field:focus { background: rgba(255, 51, 85, 0.35); }
    
    /* Field numbers for mapping */
    .map-label {
      position: absolute;
      left: 50%;
      transform: translateX(-50%);
      color: rgba(255, 51, 85, 0.9);
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.05em;
      pointer-events: none;
      z-index: 10;
    }
    
    /* Positioning - adjustable by user in px */
    #label-1 { top: calc(42% + 20px); left: calc(50% + 30px); transform: translateX(-50%); }  /* adjusted */
    #label-2 { top: calc(56% - 22px); }
    #label-3 { top: calc(70% - 22px); }
    
    #field-username { top: calc(42% + 20px); left: calc(50% + 30px); transform: translateX(-50%); }  /* adjusted */
    #field-password { top: 56%; }
    #btn-invite {
      position: absolute;
      left: 50%;
      top: 70%;
      transform: translateX(-50%);
      width: 340px;
      max-width: 90vw;
      padding: 18px 20px;
      background: rgba(255, 51, 85, 0.25);
      border: none;
      border-radius: 0;
      color: #fff;
      font-size: 16px;
      font-weight: 600;
      cursor: pointer;
      font-family: inherit;
      text-transform: uppercase;
      letter-spacing: 0.1em;
      transition: background 0.2s;
    }
    #btn-invite:hover { background: rgba(255, 51, 85, 0.4); }
    #btn-invite:active { background: rgba(255, 51, 85, 0.5); }

    .toast {
      position: fixed;
      bottom: 30px;
      left: 50%;
      transform: translateX(-50%) translateY(100px);
      background: #ff3355;
      color: white;
      padding: 12px 24px;
      border-radius: 8px;
      font-weight: 600;
      opacity: 0;
      transition: all 0.3s;
      z-index: 1000;
    }
    .toast.show { transform: translateX(-50%) translateY(0); opacity: 1; }
    .toast.success { background: #00ff88; }
  </style>
</head>
<body>
  <!-- Mapping numbers -->
  <div class="map-label" id="label-1">1</div>
  <div class="map-label" id="label-2">2</div>
  <div class="map-label" id="label-3">3</div>

  <!-- Element 1: Username -->
  <input type="text" id="field-username" class="map-field" placeholder="" autocomplete="username" spellcheck="false">

  <!-- Element 2: Password -->
  <input type="password" id="field-password" class="map-field" placeholder="" autocomplete="current-password">

  <!-- Element 3: Invite/Onboarding Button -->
  <button id="btn-invite"></button>

  <div class="toast" id="toast"></div>

  <script>
    const username = document.getElementById('field-username');
    const password = document.getElementById('field-password');
    const inviteBtn = document.getElementById('btn-invite');
    const toast = document.getElementById('toast');

    function showToast(msg, success = false) {
      toast.textContent = msg;
      toast.className = 'toast' + (success ? ' success' : '');
      toast.classList.add('show');
      setTimeout(() => toast.classList.remove('show'), 4000);
    }

    // EVENT 1: Enter in password field (Element 2) = LOGIN
    password.addEventListener('keypress', (e) => {
      if (e.key === 'Enter') doLogin();
    });

    async function doLogin() {
      const u = username.value.trim();
      const p = password.value;
      if (!u || !p) { showToast('Введите логин и пароль'); return; }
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
        } else { showToast(data.error || 'Неверные данные'); }
      } catch (e) { showToast('Ошибка соединения'); }
    }

    // EVENT 2: Click on button 3 = OPEN ONBOARDING
    inviteBtn.addEventListener('click', () => {
      window.location.href = '/register';
    });
  </script>
</body>
</html>
```

## Go Server Requirements

1. **Root handler** serves `login.html` from dataDir root
2. **No `/login` route** — removed to avoid conflict
3. **No `/register` route** — user will design their own page at `/register`
4. **API endpoints** (unchanged):
   - `POST /api/auth/login` — returns `access_token`, `refresh_token`, `user`
   - `POST /api/auth/register` — requires `invite_token`, returns user
   - `POST /api/auth/refresh` — token refresh
5. **Dashboard** at `/dashboard/` requires auth (JWT in Authorization header)
6. **Static assets** at `/dashboard/assets/` — serves background image

## Server Launch Command

```bash
cd /home/thomas/ParanoidX
./ParanoidX -listen 0.0.0.0:8000 -data /home/thomas/.local/share/ParanoidX
```

## Positioning Adjustment Pattern

When user says "move field X down Y px, right Z px":

```css
/* Before */
#field-username { top: 42%; }

/* After */
#field-username { 
  top: calc(42% + 20px); 
  left: calc(50% + 30px); 
  transform: translateX(-50%); 
}

/* Label moves with field */
#label-1 { 
  top: calc(42% + 20px - 22px); 
  left: calc(50% + 30px); 
  transform: translateX(-50%); 
}
```

## Verification Checklist

- [ ] `/` returns 200 with login HTML
- [ ] Background image loads at `/dashboard/assets/images/onboarding-center.jpg`
- [ ] 3 red semi-transparent overlays visible (numbered 1, 2, 3)
- [ ] Enter in password field → login → redirect to `/dashboard/`
- [ ] Click on button 3 → navigate to `/register`
- [ ] Admin login works: `admin` / `BabaYaga#878`
- [ ] Toast notifications appear for errors/success

## Files to Maintain

| File | Location | Purpose |
|------|----------|---------|
| `login.html` | `/home/thomas/ParanoidX/dashboard/pages/login.html` | Source template |
| `login.html` | `/home/thomas/.local/share/ParanoidX/login.html` | Runtime (dataDir root) |
| `onboarding-center.jpg` | `/home/thomas/ParanoidX/dashboard/assets/images/onboarding-center.jpg` | Background image |
| `onboarding-center.jpg` | `/home/thomas/.local/share/ParanoidX/assets/images/onboarding-center.jpg` | Runtime image |

## Related

- `references/background-login-page-pattern.md` — Earlier background-only pattern
- `references/auth-flow-fixes-2026-08-23.md` — Auth flow fixes
- `references/complete-rebranding-simplex-royal-to-pxnode-2026-08-23.md` — Full rebranding