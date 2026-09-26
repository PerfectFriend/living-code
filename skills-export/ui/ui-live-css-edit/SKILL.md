---
name: ui-live-css-edit
description: Make precise live HTML/CSS tweaks and preview changes.
---
# UI Live CSS/HTML Edit

## When to use
When you need to make precise visual adjustments to a web interface by editing HTML/CSS and seeing changes in real time via a preview.

## Workflow
1. Open the target HTML file in the editor (or locate it).
2. Make a small change to the style or position of an element (e.g., adjust `left`, `top`, `width`, `font-size`, `background`).
3. Save the file.
4. If there is a separate preview copy, copy the edited file to the preview location.
5. Refresh the preview (hard reload) to see the change.
6. Repeat until the desired visual result is achieved.

## Tips
- Use `left` and `top` for absolute positioning adjustments.
- Use `width` and `height` for size changes.
- Use `font-size` for text size adjustments.
- Use `background` and `color` for visual feedback.
- Use hard refresh (Ctrl+Shift+R) to bypass cache.
- Keep changes small and verify each step.

## Pitfalls
- Forgetting to copy the file to the preview location if the preview uses a different copy.
- Forgetting to hard refresh, leading to seeing cached version.
- Over-adjusting in one step; make incremental changes.
- Not verifying that the change actually moved the element as expected.

## Session-specific detail
See references/superguard-menu-tweak-2026-08-20.md for the exact adjustments made in this session.