# Session Example: Creating an Image Map for AI GUARDIAN Dashboard

## Goal
Create an HTML image map for the left navigation panel of the AI GUARDIAN dashboard using vision-guided coordinate extraction.

## Steps

### 1. Image Capture
- Used `computer_use(action='capture', mode='som')` to capture the dashboard screen
- Obtained a screenshot with numbered overlays and accessibility tree

### 2. Vision Model Prompt
Sent the captured image to `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning` with the prompt:
```
For each of the seven menu items in the left navigation panel (Projects, Cameras, Detectors, Executors, Alarms, Notifiers, System), provide the bounding box as percentages of image width and height: x_min%, y_min%, x_max%, y_max% where (0%,0%) is top-left. Return a JSON object with keys as the English label and values as an array of four numbers [x_min, y_min, x_max, y_max].
```

### 3. Vision Model Response
Received the following percentages:
```
{
  "Projects": [8, 22, 18, 28],
  "Cameras": [8, 28, 18, 34],
  "Detectors": [8, 34, 18, 40],
  "Executors": [8, 40, 18, 46],
  "Alarms": [8, 46, 18, 52],
  "Notifiers": [8, 52, 18, 58],
  "System": [8, 58, 18, 64]
}
```

### 4. Coordinate Conversion
Converted percentages to pixel coordinates for a 1280x720 image:
- Projects: (102, 158, 230, 202)
- Cameras: (102, 202, 230, 245)
- Detectors: (102, 245, 230, 288)
- Executors: (102, 288, 230, 331)
- Alarms: (102, 331, 230, 374)
- Notifiers: (102, 374, 230, 418)
- System: (102, 418, 230, 461)

### 5. Image Map Creation
Created `/home/thomas/SuperGuard/web-dashboard/public/index.html` with:
```html
<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <title>AI GUARDIAN Menu</title>
    <style>
        body { margin: 0; padding: 0; background: #000; }
        img { display: block; width: 100%; height: auto; }
    </style>
</head>
<body>
    <img src="/grok-menu.jpg" alt="AI GUARDIAN Menu" usemap="#menu-map">
    <map name="menu-map">
        <area shape="rect" coords="102,158,230,202" href="/sites" target="_blank" alt="Projects">
        <area shape="rect" coords="102,202,230,245" href="/cameras" target="_blank" alt="Cameras">
        <area shape="rect" coords="102,245,230,288" href="/detectors" target="_blank" alt="Detectors">
        <area shape="rect" coords="102,288,230,331" href="/actuators" target="_blank" alt="Executors">
        <area shape="rect" coords="102,331,230,374" href="/alarms" target="_blank" alt="Alarms">
        <area shape="rect" coords="102,374,230,418" href="/notifiers" target="_blank" alt="Notifiers">
        <area shape="rect" coords="102,418,230,461" href="/system" target="_blank" alt="System">
    </map>
</body>
</html>
```

### 6. Verification
- Started Vite dev server on port 5175
- Verified that the image loads correctly
- Confirmed that clicking each area navigates to the corresponding route

## Lessons Learned
- Combining `computer_use` with vision models enables precise interactions with UI elements that may not be well-represented in accessibility trees
- Percentage-based coordinates from vision models are resolution-independent and can be easily converted to pixels
- HTML image maps provide a simple way to create clickable regions on images without requiring complex frontend frameworks
- Always verify the results of vision-guided actions by testing the actual interactions

## References Used
- `references/vision-model-prompt.txt`: The exact prompt sent to the vision model