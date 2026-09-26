---
name: pixel-perfect-ui-tuning
description: Pixel-perfect UI tuning in HTML/CSS.
---
**Trigger:** User needs to adjust positions, sizes, fonts, or colors of UI elements defined in an HTML/CSS interface, especially when working with a base image and clickable areas (image maps) or overlaid panels.

**Context:** This skill is useful when fine‑tuning a web‑based dashboard or menu where elements must align precisely with a design mockup, using pixel coordinates, percentage‑based positioning, and incremental adjustments.

**Steps:**
1. **Identify the target element** (e.g., a `<div class="metric-panel">`, an `<area>` in an image map, or an overlay).
2. **Determine the current CSS properties** affecting position (`left`, `top`, `width`, `height`) and appearance (`font-size`, `background`, `color`).
3. **Adjust incrementally**:
   - For horizontal moves: change `left` by ±px or %.
   - For vertical moves: change `top` by ±px or %.
   - For size: change `width`/`height` by px or %.
   - For font: adjust `font-size` (px, pt, rem).
   rem).
   - For color: update `background` or `color` values.
4. **Use cache‑busting** on any referenced assets (e.g., add `?v=<increment>` to image URLs) to ensure the browser loads the latest version.
5. **Validate changes** by hard‑refreshing the page (`Ctrl+Shift+R`) and visually confirming alignment with the reference design.
6. **Iterate** until the element matches the specification.

**Pitfalls:**
- Forgetting to hard‑refresh can make it seem like changes didn’t apply.
- Using percentage‑based `left`/`top` without accounting for the containing block’s dimensions can cause unexpected shifts.
- Over‑specifying both `left` and `right` (or `top` and `bottom`) may lead to conflicts; stick to one pair.
- When adjusting width/height, remember that padding and borders affect the final rendered size unless `box-sizing: border-box` is set.
- Changing font size may affect layout if the container relies on intrinsic text size; consider updating line‑height or container height accordingly.

**References:**
- See `references/session-summary.md` for a concrete example from the AI GUARDIAN menu tuning session.
- General CSS positioning: https://developer.mozilla.org/en-US/docs/Web/CSS/position

**Notes:**
- Prefer pixel adjustments when aligning to a fixed‑size mockup; use percentages for responsive layouts.
- Keep a log of adjustments (e.g., in a comment in the HTML) to facilitate rollback or future tuning.