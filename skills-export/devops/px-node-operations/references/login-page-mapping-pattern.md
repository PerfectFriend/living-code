# Login Page Mapping Pattern — Invisible Fields Over Background Image

## Context
Built during session 2026-08-23 for PXNode dashboard. The login page uses a full-screen background image with **completely invisible input fields** positioned via CSS `calc()` to align with visual elements in the background image.

## Pattern

### HTML Structure
```html
<body>
  <style>
    /* Background image covers full page */
    body { background: url('/dashboard/assets/images/onboarding-center.jpg') center/cover no-repeat; }
    
    /* Invisible fields - no borders, no backgrounds, only matrix green text */
    #field-username, #field-password {
      position: absolute;
      background: transparent;
      border: none;
      outline: none;
      color: #00ff41;
      font-family: 'Courier New', monospace;
      caret-color: #00ff41;
      text-shadow: 0 0 8px #00ff41;
    }
    
    /* Eye button - invisible clickable area */
    .eye-btn {
      position: absolute;
      background: transparent;
      border: none;
      cursor: pointer;
    }
  </style>
  
  <input type="text" id="field-username" autocomplete="username">
  <input type="password" id="field-password" autocomplete="current-password">
  <button class="eye-btn" id="eye-btn" aria-label="Show password"></button>
  <button id="btn-invite">...</button>
</body>
```

### CSS Positioning (Calculated from Background Image)
```css
/* Field 1 - Username */
#field-username {
  top: calc(42% + 30px);
  left: calc(50% + 75px);
  transform: translateX(-50%);
  width: 289px;
  height: 60px;
  font-size: 40px;
}

/* Field 2 - Password */
#field-password {
  top: calc(56% + 15px);
  left: calc(50% + 120px);
  transform: translateX(-50%);
  width: 218px;
  height: 60px;
  font-size: 28px;
}

/* Eye button - shares border with password field */
.eye-btn {
  top: calc(56% + 15px);
  left: calc(50% + 338px);  /* password field right edge: 120 + 218 = 338 */
  width: 100px;
  height: 100px;
}

/* Invite button */
#btn-invite {
  top: calc(70% + 30px);
  left: 50%;
  transform: translateX(-50%);
  width: 476px;
  height: 84px;
  font-size: 35px;
}
```

### JavaScript Events
```javascript
// Enter in password field → login
passwordField.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') handleLogin();
});

// Eye button click → toggle password masking
eyeBtn.addEventListener('click', () => {
  const isPassword = passwordField.type === 'password';
  passwordField.type = isPassword ? 'text' : 'password';
  eyeBtn.setAttribute('aria-label', isPassword ? 'Hide password' : 'Show password');
});

// Invite button click → /register page
inviteBtn.addEventListener('click', () => {
  window.location.href = '/register';
});
```

### Key Principles
1. **Zero visual chrome** — fields are truly invisible (transparent, no border, no background)
2. **Matrix green text** — `#00ff41` with glow text-shadow for terminal aesthetic
3. **Calc-based positioning** — responsive to viewport, anchored to percentage positions
4. **Shared borders** — eye button `left` exactly equals password field right edge
5. **Event-driven** — Enter key submits, eye toggles, invite navigates
6. **Background image swap** — single file replace at `/dashboard/assets/images/onboarding-center.jpg`

### Mapping Workflow
1. Open background image in editor
2. Measure field positions as percentages from center
3. Convert to `calc(50% + Xpx)` / `calc(50% + Ypx)`
4. Test in browser, adjust by pixel increments
5. Lock positions once aligned

### Files
- `/home/thomas/ParanoidX/dashboard/pages/login.html` — source
- `/home/thomas/.local/share/ParanoidX/login.html` — served copy
- `/home/thomas/.local/share/ParanoidX/assets/images/onboarding-center.jpg` — background (610 KB JPEG)