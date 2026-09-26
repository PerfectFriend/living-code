# Transparent Matrix Input Coordinates — Session Reference

**Session:** Onboarding redesign with GIMP coordinate extraction  
**User:** Russian informal tone, high autonomy, zero tolerance for fluff  
**Background image:** 1152×768 JPEG  
**Design canvas:** 1920×1080  
**Scale factor:** 5/3 = 1.666...

## GIMP → Design Coordinate Conversions (all ×5/3)

| Element | GIMP X | GIMP Y | GIMP W | GIMP H | Design X | Design Y | Design W | Design H | Notes |
|---------|--------|--------|--------|--------|----------|----------|----------|----------|-------|
| Username field | 525 | 415 | 190 | 30 | 875.00 | 691.67 | 316.67 | 50.00 | Above center line |
| **Password field** | **555** | **470** | **120** ⭐ | **33** | **925.00** | **783.33** | **200.00** | **55.00** | ⭐ User-specified width 120px in image |
| Eye toggle | 686 | 470 | 34 | 35 | 1143.33 | 783.33 | 56.67 | 58.33 | Right of password field |
| Register button | 428 | 534 | 292 | 42 | 713.33 | 898.33 | 486.67 | 70.00 | Below center line |

⭐ = Critical user-specified dimension from conversation

## User Correction Signals (embed in future sessions)

- "убери всё что там непрозрачное" → Strip ALL `background` properties from input containers
- "только текст светлозелёным хакерским шрифтом" → No borders, no padding, zero hitboxes
- "размер поля для пароля ошибся сделай 120" → Always use 120px in GIMP space (200px design)
- "ведь дали координаты" → Always convert from image space; never assume native 1920×1080
- "вижу подсветку фона" → Check `backgroundImage: 'none !important'` and `WebkitBoxShadow: 'inset 0 0 0 1000px transparent !important'`

## Zero-Background CSS Template

```css
input {
  background: 'transparent';
  border: 'none';
  outline: 'none';
  borderRadius: '0';
  padding: '0';
  WebkitTextFillColor: '#00ff41';
  backgroundColor: 'transparent !important';
  backgroundImage: 'none !important';
  WebkitBoxShadow: 'inset 0 0 0 1000px transparent !important';
  color: '#00ff41';
  fontFamily: '"JetBrains Mono", "Fira Code", "Source Code Pro", monospace';
  textShadow: '0 0 10px #00ff41, 0 0 20px #00ff41, 0 0 30px #00ff41';
  caretColor: '#00ff41';
  fontSize: `${16 * scale}px`;
}
```

## Troubleshooting Checklist

- [ ] No visible background on any input after deployment
- [ ] Only `#00ff41` matrix-green text visible
- [ ] Triple glow effect: `0 0 10px, 0 0 20px, 0 0 30px`
- [ ] No Chrome/Safari autofill yellow highlight
- [ ] Password width = 200px in design space (120px × 5/3)
- [ ] Page scales uniformly — MapGrid stays in sync
- [ ] Enter key submits form; 30s error countdown works