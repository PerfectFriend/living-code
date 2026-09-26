---
name: dashboard-image-map
description: Create HTML image maps for dashboard with clickable areas.
---
# Dashboard Image Map Skill

## When to Use
Use this skill when you need to create an HTML image map for a dashboard with interactive clickable areas and overlay panels for displaying metrics or information. This is particularly useful for creating a visual dashboard where users can click on different sections of an image to navigate to different parts of the application.

## Workflow

### 1. Prepare the Base Image
- Start with an image that represents your dashboard layout (e.g., `grok-menu.jpg`).
- Ensure the image dimensions are known (width × height in pixels).

### 2. Create the HTML Structure
```html
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>Dashboard Menu</title>
    <style>
        body { margin: 0; padding: 0; background: #000; position: relative; }
        img { display: block; width: 100%; height: auto; }
        .metric-panel {
            position: absolute;
            /* Will be set per panel */
            width: 192px;
            height: 72px;
            background: #000011; /* Very dark blue, nearly black */
            color: #fff;
            font-family: monospace;
            font-size: 34.992px;
            display: flex;
            align-items: center;
            justify-content: center;
            pointer-events: none;
        }
    </style>
</head>
<body>
    <img src="/path/to/your/image.jpg" alt="Dashboard Menu" usemap="#dashboard-map" width="IMAGE_WIDTH" height="IMAGE_HEIGHT">
    <!-- Metric panels will be inserted here -->
    <map name="dashboard-map">
        <!-- Interactive areas will be defined here -->
    </map>
</body>
</html>
```

### 3. Define Interactive Areas
- Use `<area>` tags within the `<map>` to define clickable regions.
- Each area should have:
  - `shape="rect"` for rectangular areas
  - `coords="x1,y1,x2,y2"` defining the top-left and bottom-right corners
  - `href="/target-path"` for the navigation destination
  - `target="_blank"` to open in a new tab (optional)
  - `alt="Description"` for accessibility

### 4. Add Overlay Panels
- For each metric or information panel, add a `<div class="metric-panel">` element.
- Position each panel using the `style` attribute with `top` and `left` values.
- Adjust `top` and `left` values in pixels or percentages to match your design.

### 5. Style and Adjust
- Modify the `.metric-panel` class in the `<style>` section to change:
  - `background`: Panel background color
  - `color`: Text color
  - `font-family`: Font family
  - `font-size`: Text size
  - `width`/`height`: Panel dimensions
- Adjust the `top` and `left` values for each panel to position them correctly.
- Iteratively adjust coordinates and positions based on user feedback or design requirements.

### 6. Test and Refine
- Open the HTML file in a browser to verify:
  - Clickable areas work correctly
  - Panels are positioned as intended
  - Text is readable and properly aligned
- Make adjustments as needed and retest.

## User Preferences (from PX Node Session)
- Panel background: Nearly black (`#000011`) with white text (`#fff`)
- Font: Monospace
- Initial font size: Adjusted via percentage reductions (final size 34.992px)
- Panel positioning: 
  - Horizontal: 5% from right edge (`left: 1108px` for 1280px width)
  - Vertical: Specific pixel positions for each metric panel (top: 50px, 194px, 338px, 482px, 626px)
- Interactive areas: Left-aligned menu with specific coordinate adjustments
- Menu item heights: First item (ОХРАНА) set to 80px height, others stacked without gaps

## Pitfalls to Avoid
- Forgetting to set `pointer-events: none` on overlay panels so they don't block clicks on underlying areas
- Using percentage-based positioning without accounting for image scaling
- Not testing in multiple browsers or screen resolutions
- Overlapping interactive areas causing unintended navigation
- Neglecting to update both the image map coordinates and panel positions when modifying the base image

## Example Values (PX Node Dashboard)
See `references/px-node-dashboard-values.md` for the exact coordinate and style values used in this session.