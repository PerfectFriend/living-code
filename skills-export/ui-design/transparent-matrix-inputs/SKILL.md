---
name: transparent-matrix-inputs
description: >-
  Create completely transparent input fields with only matrix-green text visible.
  User requires zero manual UI styling intervention — all backgrounds, borders,
  and shadows must be stripped. Preferred for matrix/paranoidX dashboard themes.
category: ui-design
tags:
  - matrix-green
  - transparent-inputs
  - ui-styling
  - frontend
  - coating
  - autofill-protection
---
# Transparent Matrix Green Input Fields

**Trigger:** Use when creating input fields that must be completely invisible — only the matrix-green text should be visible, with no backgrounds, borders, box-shadows, or rounded corners.

**User preference:** User explicitly requires zero manual intervention on UI styling, prefers vision-based UI mapping, and becomes frustrated when fields have any semi-transparent backgrounds or visible borders. User corrected multiple times on this pattern.

## 1. Coordinate Conversion Pattern

When working with background images of different resolutions than the design canvas:

- **Image resolution:** 1152×768 (common onboarding/banner image size)
- **Design canvas:** 1920×1080
- **Scale factor:** `1920/1152 = 5/3 = 1.666...`
- **Conversion:** Multiply all GIMP/design-tool coordinates by `5/3`
- **Account for:** `objectFit: 'cover'` may crop 100px vertically — adjust y-coordinates if elements appear shifted

**Example:**
```
GIMP coordinate (555, 470) → Design coordinate (925, 783.33)
GIMP width 120      → Design width 200
```

## 2. Zero-Background Input Styling

**Never** use these properties on input elements:

- `background: ` (any value, even 'transparent' can show browser autofill yellow)
- `border: ` (any non-zero width)
- `borderRadius: ` (any value > 0)
- `padding: ` (any horizontal value creates invisible hitbox expansion)
- `box-shadow: ` (any value)
- `outline: ` (any value)

**Always use these (in order, all required):**

```css
input {
  /* Core invisibility */
  background: 'transparent';
  border: 'none';
  outline: 'none';
  borderRadius: '0';
  padding: '0';
  
  /* Autofill protection — critical, overrides browser defaults */
  WebkitTextFillColor: '#00ff41';
  backgroundColor: 'transparent !important';
  backgroundImage: 'none !important';
  WebkitBoxShadow: 'inset 0 0 0 1000px transparent !important';
  
  /* Matrix green styling */
  color: '#00ff41';
  fontFamily: '"JetBrains Mono", "Fira Code", "Source Code Pro", monospace';
  textShadow: '0 0 10px #00ff41, 0 0 20px #00ff41, 0 0 30px #00ff41';
  caretColor: '#00ff41';
  
  /* Font sizing scales with container */
  fontSize: ``${baseSize * scale}px``;
}
```

## 3. Scaling Container Pattern

All elements must scale together when the viewport resizes:

```jsx
<div
  style={{
    position: 'fixed',
    top: 0,
    left: 0,
    width: 1920,
    height: 1080,
    transform: `scale(${scale})`,
    transformOrigin: 'top left',  /* CRITICAL — anchors to top-left */
    pointerEvents: 'none',        /* Let children handle input */
  }}
>
  {/* Everything inside: background, grid, form, buttons */}
  {/* All coordinates in design pixels (1920×1080) */}
</div>
```

**Scale calculation:**
```javascript
const scaleX = vw / 1920;
const scaleY = vh / 1080;
setScale(Math.min(scaleX, scaleY));  /* Use min to prevent overflow */
```

## 4. GIMP-to-Design Coordinate Conversion

**Step 1:** Measure elements in GIMP on the 1152×768 image
**Step 2:** Convert to design coordinates by multiplying by `5/3`
**Step 3:** Apply as `left`, `top`, `width`, `height` in absolute-positioned divs

**Common elements and their converted values:**

| Element | GIMP X | GIMP Y | GIMP W | GIMP H | Design W | Design Note |
|---------|--------|--------|--------|--------|----------|-------------|
| Username field | 525 | 415 | 190 | 30 | 316.67 | Above center |
| Password field | 555 | 470 | 120 ⭐ | 33 | 200 ⭐ | **User-specified width** |
| Eye toggle | 686 | 470 | 34 | 35 | 56.67 | Right of password |
| Register button | 428 | 534 | 292 | 42 | 486.67 | Below center |

⭐ = User-specified dimension; adjust if visual alignment is off by < 5px

## 5. Verification Checklist

After deployment, confirm:

- [ ] No visible background on any input (username/password/toggle/button)
- [ ] Only matrix green `#00ff41` text is visible
- [ ] Text has the triple glow: `0 0 10px, 0 0 20px, 0 0 30px`
- [ ] Font is JetBrains Mono (or similar monospace)
- [ ] No browser autofill yellow highlight appears
- [ ] Page scales uniformly on resize — MapGrid and all elements stay in sync
- [ ] Password field width matches GIMP 120px specification (200px design space)
- [ ] Enter key submits login form
- [ ] Error countdown (30s) works correctly on failed auth

## 6. Pitfalls & User Corrections

**User correction signals (embed these):**

- "убери всё что там непрозрачное" — always strip RED_BG and similar backgrounds
- "только текст светлозелёным хакерским шрифтом" — no borders, no padding, zero hitboxes
- "сдвинь невидимую кнопку влево на 10 пикселей" — adjust left coordinate if eye button sits too right
- "такая хернюка" / "опять всё поломалось" — when user expresses frustration, strip ALL container backgrounds immediately
- "ведь дали координаты" — always convert from image space; never assume 1920×1080 natively
- "вижу подсветку фона" — check for `backgroundImage: 'none !important'` and `WebkitBoxShadow: 'inset 0 0 0 1000px transparent !important'`
- "размер поля для пароля ошибся сделай 120" — always honor user-specified image-space widths

**Never** assume the image is 1920×1080 natively — always apply the `5/3` conversion factor.

**When in doubt:** Remove any `background` property from input containers. The user has explicitly stated "нигде никаких фонов" (nowhere any backgrounds).

## 7. Related Skills

This skill integrates with:
- `superguard-onboarding-patterns` — broader onboarding UI patterns
- `pxnode-frontend-development` — frontend development for PX Node stack
- `matrix-green-ui-styling` — consistent matrix aesthetic across components