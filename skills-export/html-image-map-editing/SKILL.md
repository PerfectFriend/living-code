---
name: html-image-map-editing
description: Edit HTML image maps and overlay panels for UI adjustments.
---
## When to use
When you need to edit an HTML image map (`<map><area ...></map>`) to adjust clickable areas, overlay panels, or reposition elements based on visual design or user feedback.

## Steps
1. **Open the HTML file** containing the image map (usually `public/index.html`).
2. **Identify the `<map>` element** and its `<area>` children.
3. **Adjust coordinates**:
   - Coordinates are in pixels relative to the image top-left.
   - Format: `coords="x1,y1,x2,y2"` for rectangles.
   - To move an area up/down, adjust y1 and y2 equally.
   - To change height, adjust y2 while keeping y1 constant (or vice versa).
   - To change width, adjust x2 while keeping x1 constant.
4. **Add overlay panels** (if needed):
   - Insert a `<div>` with class (e.g., `.metric-panel`) inside `<body>`.
   - Set `position: absolute; left: <px>; top: <px>; width: <px>; height: <px>;`.
   - Style background, color, font-size, alignment as required.
   - Use `pointer-events: none;` to let clicks pass through to underlying areas.
5. **Update font sizes**:
   - Modify `font-size` in CSS for overlay classes.
   - Use relative adjustments (e.g., multiply by 0.9 for 10% reduction).
6. **Test changes**:
   - Save the file.
   - If using a dev server, run `npm run dev` and open `http://localhost:5173`.
   - Alternatively, open the HTML file directly in a browser.
   - Verify that clickable areas align with visual elements and overlays appear correctly.
7. **Copy to project root** (if needed):
   - `cp public/index.html index.html` to keep a backup copy.

## Pitfalls
- Forgetting to update both copies (`public/index.html` and root `index.html`) leads to mismatched behavior.
- Setting `top` or `left` values outside image bounds makes overlays invisible.
- Using `font-size` too large may overflow the panel; test readability.
- Missing `pointer-events: none;` causes overlays to block clicks on underlying areas.
- Not preserving the order of `<area>` elements can affect readability but does not affect functionality.

## Example
```html
<map name="menu-map">
  <area shape="rect" coords="102,0,230,50" href="/" target="_blank" alt="Dashboard">
  <area shape="rect" coords="102,55,230,135" href="/oxrana" target="_blank" alt="ОХРАНА">
  ...
</map>
<div class="metric-panel" style="top:25px; left:1108px; width:192px; height:72px;">
  Метрика 2
</div>
```

## References
- See `references/css-metrics.md` for typical metric panel CSS values.
- See `templates/area-coords.txt` for a template of area coordinates.