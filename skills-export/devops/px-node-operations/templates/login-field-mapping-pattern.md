# Login Page Field Mapping Template

## Pattern: Iterative Absolute Positioning

When mapping transparent input fields over a background image, use this iterative approach:

### 1. Base CSS Structure
```html
<style>
/* Transparent input fields - only text visible */
#field-username,
#field-password {
    position: absolute;
    background: transparent !important;
    border: none !important;
    outline: none !important;
    box-shadow: none !important;
    color: #ffffff !important;
    font-family: 'Courier New', monospace !important;
    font-size: 24px !important;
    /* Autofill prevention */
    -webkit-text-fill-color: #ffffff !important;
    transition: background-color 50000s ease-in-out 0s !important;
}
</style>
```

### 2. Initial Position (Approximate)
```css
#field-username {
    top: calc(42% + 30px);
    left: calc(50% + 75px);
    width: 289px;
}
#field-password {
    top: calc(56% + 15px);
    left: calc(50% + 130px);
    width: 289px;
}
```

### 3. Alignment Iteration
```css
/* Make widths match for perfect alignment */
#field-username,
#field-password {
    width: 405px;  /* 40% wider */
    left: calc(50% - 52px);  /* Centered: 50% - width/2 */
}
```

### 4. Micro-Adjustments (Absolute Pixels)
```css
/* Each adjustment = calc(base + offset) */
#field-username {
    top: calc(42% - 20px);  /* UP 50px from original */
    left: calc(50% - 52px); /* RIGHT 150px from original */
}
#field-password {
    top: calc(56% - 35px);  /* UP 50px from original */
    left: calc(50% - 52px); /* RIGHT 150px from original */
}
```

### 5. Final Black Background (Production)
```css
#field-username,
#field-password {
    background: #000000 !important;  /* Opaque black, never changes */
}

/* Aggressive autofill override */
#field-username:focus,
#field-password:focus,
#field-username:-webkit-autofill,
#field-password:-webkit-autofill {
    background: #000000 !important;
    -webkit-text-fill-color: #ffffff !important;
    transition: background-color 50000s ease-in-out 0s !important;
}
```

### 6. Eye Button Positioning (Relative to Password Field)
```css
.eye-btn {
    /* Password: left: calc(50% + 28px), width: 410px */
    /* Right edge: calc(50% + 438px) */
    left: calc(50% + 448px);  /* 10px gap from right edge */
    top: calc(56% - 21px);    /* Aligned with password top */
    width: 80px;
    height: 80px;
    z-index: 20;  /* Above password field */
}

/* Matrix-style glowing eye SVG */
.eye-btn svg {
    width: 64px;
    height: 64px;
    filter: drop-shadow(0 0 8px #00ff41) drop-shadow(0 0 16px #00ff41);
}
.eye-btn:hover svg {
    filter: drop-shadow(0 0 16px #00ff41) drop-shadow(0 0 32px #00ff41);
}
```

### 7. JavaScript Toggle
```javascript
eyeBtn.addEventListener('click', (e) => {
    e.preventDefault();
    e.stopPropagation();
    const isPassword = passwordField.type === 'password';
    passwordField.type = isPassword ? 'text' : 'password';
    eyeBtn.classList.toggle('toggled', !isPassword);
});
```

### 8. Invite/Register Button
```css
#btn-invite {
    left: 50%;
    top: calc(70% + 30px);
    transform: translateX(-50%);
    width: 481px;
    background: transparent;  /* No background */
    color: #00ff41;
    text-shadow: 0 0 8px #00ff41;
}
```

```javascript
inviteBtn.addEventListener('click', () => {
    window.location.href = '/register/';
});
```

## Key Principles

1. **Use `calc()` for all positions** — maintains responsiveness
2. **Align fields horizontally** — same `left` value = perfect vertical stack
3. **Move in absolute pixels** — `calc(base + 10px)` not percentages
4. **Black background for production** — `!important` with autofill overrides
5. **Eye button z-index > field z-index** — clickable area above field
6. **All adjustments are cumulative** — each prompt builds on previous
7. **Deploy after EVERY change** — verify in browser immediately
8. **Grid overlay (MapGrid)** — save to vault, remove when done