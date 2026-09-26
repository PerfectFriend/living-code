---
name: superguard-dashboard-metric
description: Edit SuperGuard dashboard metric panels position size
category: frontend
---
# SuperGuard Dashboard Metric Panel Adjustment

Use this skill when the user asks to move, resize, restyle, or recenter the metric panels on the right side of the SuperGuard dashboard.

## Workflow
1. Edit `public/index.html` (and copy to root `index.html`).
2. Locate `.metric-panel` CSS class and inline styles.
3. Adjust `left`, `top`, `width`, `height` as requested.
4. Ensure centering via `display:flex; align-items:center; justify-content:center;`.
5. Update cache-busting query param on the image (`?v=XX`).
6. Verify with hard refresh (Ctrl+Shift+R).

## Pitfalls
- Forgetting to edit both HTML files.
- Using only `text-align:center` without flex for vertical centering.
- Changing width without adjusting `left` causes overlap.
- Over‑specific pixel values may break on different resolutions.

## References
- references/superguard-dashboard-structure.md
- references/css-flex-centering.md